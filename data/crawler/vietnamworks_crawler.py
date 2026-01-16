# File: crawler/vietnamworks_crawler.py
import time
import logging
import os
import sys
import re
import json
from bs4 import BeautifulSoup

# --- SELENIUM IMPORTS ---
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)
from database_manager import setup_database, save_job_to_db  # noqa: E402

crawler_dir = os.path.dirname(os.path.abspath(__file__))
LAST_PAGE_FILE = os.path.join(crawler_dir, 'last_page.txt')
FAILED_LOG_FILE = os.path.join(crawler_dir, 'failed_pages.log')
SOURCE_NAME = 'vietnamworks'

def setup_logging():
    logger = logging.getLogger(f'{SOURCE_NAME}_scraper')
    logger.setLevel(logging.INFO)
    if logger.hasHandlers():
        logger.handlers.clear()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    scraper_log_path = os.path.join(project_root, 'scraper.log')
    file_handler = logging.FileHandler(scraper_log_path, mode='a', encoding='utf-8')
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger

def write_last_page(source, page_num, logger):
    progress = {}
    try:
        if os.path.exists(LAST_PAGE_FILE):
            with open(LAST_PAGE_FILE, 'r') as f:
                for line in f:
                    if ':' in line:
                        key, value = line.strip().split(':', 1)
                        progress[key] = int(value)
        progress[source] = page_num
        with open(LAST_PAGE_FILE, 'w') as f:
            for key, value in progress.items():
                f.write(f"{key}:{value}\n")
    except Exception as e:
        logger.error(f"Không thể ghi vào file lưu tiến trình '{LAST_PAGE_FILE}': {e}")

def read_last_page(source, logger):
    try:
        if os.path.exists(LAST_PAGE_FILE):
            with open(LAST_PAGE_FILE, 'r') as f:
                for line in f:
                    if ':' in line:
                        key, value = line.strip().split(':', 1)
                        if key == source:
                            return int(value)
    except Exception as e:
        logger.error(f"Không thể đọc file lưu tiến trình '{LAST_PAGE_FILE}': {e}")
    return 0

def create_driver():
    """Tạo Chrome driver với các options cần thiết"""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--log-level=3')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    return webdriver.Chrome(options=options)


def scrape_job_detail(driver, job_url, logger):
    """Vào trang chi tiết job để lấy description"""
    try:
        driver.get(job_url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, 'main'))
        )
        time.sleep(2)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # Tìm phần mô tả công việc - thường nằm trong các div có chứa text dài
        description = ""
        
        # Tìm các section có tiêu đề "Mô tả công việc" hoặc tương tự
        all_text_blocks = soup.find_all(['div', 'section'], recursive=True)
        for block in all_text_blocks:
            text = block.get_text(strip=True)
            # Tìm block có chứa nội dung mô tả (thường dài và có các từ khóa)
            if len(text) > 200 and any(kw in text.lower() for kw in ['yêu cầu', 'mô tả', 'trách nhiệm', 'requirement', 'description', 'responsibility']):
                if len(text) > len(description):
                    description = text[:2000]  # Giới hạn 2000 ký tự
                    break
        
        return description if description else "N/A"
    except Exception as e:
        logger.warning(f"Không lấy được description từ {job_url}: {e}")
        return "N/A"

def scrape_single_page(page, db_conn, db_cursor, logger, get_description=False):
    url = f"https://www.vietnamworks.com/viec-lam?g=5&page={page}"
    logger.info(f"[{SOURCE_NAME.upper()}] Bắt đầu cào trang {page}...")
    
    driver = None
    try:
        driver = create_driver()
        driver.get(url)

        # Xử lý cookie popup nếu có
        try:
            cookie_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.ID, "accept-cookie-policy"))
            )
            cookie_button.click()
            logger.info("Đã tự động chấp nhận cookie.")
        except (TimeoutException, NoSuchElementException):
            pass
        
        # Chờ danh sách job load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "block-job-list"))
        )

        # Cuộn trang để load hết dữ liệu
        logger.info("Bắt đầu cuộn trang...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        for _ in range(5):  # Giới hạn số lần cuộn
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1.5)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
        
        # Lấy danh sách job cards
        job_card_elements = driver.find_elements(By.CLASS_NAME, "view_job_item")
        if not job_card_elements:
            logger.warning(f"Không tìm thấy tin tuyển dụng nào trên trang {page}.")
            return "stop", 0

        newly_saved_count = 0
        old_job_count = 0
        
        for card_element in job_card_elements:
            try:
                card_html = card_element.get_attribute('outerHTML')
                soup = BeautifulSoup(card_html, 'html.parser')

                # === LẤY JOB URL VÀ JOB ID ===
                title_link = soup.find('h2')
                if title_link:
                    title_link = title_link.find('a')
                if not title_link:
                    continue
                
                job_link = title_link.get('href', '')
                if not job_link:
                    continue
                if not job_link.startswith('http'):
                    job_link = "https://www.vietnamworks.com" + job_link

                job_id_match = re.search(r'-(\d+)-jv', job_link)
                if not job_id_match:
                    continue
                job_id = job_id_match.group(1)
                formatted_job_id = f"{SOURCE_NAME}_{job_id}"
                
                # Kiểm tra job đã tồn tại chưa
                db_cursor.execute("SELECT 1 FROM jobs WHERE JobID = ?", (formatted_job_id,))
                if db_cursor.fetchone():
                    old_job_count += 1
                    continue

                # === LẤY TITLE ===
                job_title = title_link.get_text(strip=True)
                # Loại bỏ prefix "Mới" hoặc "Mới " ở đầu title
                if job_title.startswith('Mới '):
                    job_title = job_title[4:]
                elif job_title.startswith('Mới'):
                    job_title = job_title[3:]

                # === LẤY COMPANY IMAGE URL ===
                company_image_url = "N/A"
                img_tag = soup.find('img')
                if img_tag:
                    src = img_tag.get('src', '')
                    if 'vietnamworks' in src:
                        company_image_url = src

                # === LẤY COMPANY NAME ===
                company_name = "N/A"
                company_link = soup.find('a', href=lambda h: h and '/nha-tuyen-dung/' in h)
                if company_link:
                    company_name = company_link.get_text(strip=True)

                # === LẤY SALARY ===
                salary = "N/A"
                salary_span = soup.find('span', class_=lambda c: c and 'cfzaBi' in str(c))
                if salary_span:
                    salary = salary_span.get_text(strip=True)
                else:
                    # Tìm span có chứa $ hoặc VND
                    for span in soup.find_all('span'):
                        text = span.get_text(strip=True)
                        if '$' in text or 'VND' in text or 'triệu' in text or '/tháng' in text:
                            salary = text
                            break

                # === LẤY LOCATION/CITY ===
                location = "N/A"
                location_span = soup.find('span', class_=lambda c: c and 'kVIiDJ' in str(c))
                if location_span:
                    location = location_span.get_text(strip=True)
                else:
                    # Tìm span có chứa tên thành phố
                    cities = ['Hà Nội', 'Hồ Chí Minh', 'Đà Nẵng', 'Cần Thơ', 'Hải Phòng', 'Bình Dương', 'Đồng Nai']
                    for span in soup.find_all('span'):
                        text = span.get_text(strip=True)
                        if any(city in text for city in cities):
                            location = text
                            break

                # === LẤY TAGS (Skills/Technologies) ===
                tags_list = []
                tag_labels = soup.find_all('label', class_=lambda c: c and 'kmcVbS' in str(c))
                for label in tag_labels:
                    tag_text = label.get_text(strip=True)
                    if tag_text and not tag_text.startswith('+'):
                        tags_list.append(tag_text)
                
                # Nếu không tìm thấy bằng class, thử tìm trong ul/li
                if not tags_list:
                    tag_items = soup.find_all('li', class_=lambda c: c and 'fhJBnx' in str(c))
                    for item in tag_items:
                        text = item.get_text(strip=True)
                        if text and not text.startswith('+'):
                            tags_list.append(text)

                tags = ', '.join(tags_list) if tags_list else "N/A"

                # === LẤY POST DATE ===
                post_date = "N/A"
                date_div = soup.find('div', class_=lambda c: c and 'cOFrSM' in str(c))
                if date_div:
                    post_date = date_div.get_text(strip=True)

                # === LẤY DESCRIPTION (nếu cần) ===
                description = "N/A"
                if get_description:
                    description = scrape_job_detail(driver, job_link, logger)

                # === PHÂN LOẠI IT ROLE TYPE ===
                it_role_type = classify_it_role(job_title, tags)
                
                # === TÁCH PROGRAMMING LANGUAGES VÀ TECHNOLOGIES ===
                main_languages, key_technologies = extract_tech_stack(tags_list)

                job_data = {
                    "JobID": formatted_job_id,
                    "Title": job_title,
                    "Company": company_name,
                    "CompanyImageURL": company_image_url,
                    "Salary": salary,
                    "Location": location,
                    "City": extract_city(location),
                    "Description": description,
                    "PostDate": post_date,
                    "Tags": tags,
                    "ITRoleType": it_role_type,
                    "MainProgrammingLanguages": main_languages,
                    "KeyTechnologies": key_technologies,
                    "Link": job_link,
                    "ScrapeDate": time.strftime('%Y-%m-%d %H:%M:%S'),
                    "Source": SOURCE_NAME.capitalize()
                }
                
                save_job_to_db(db_cursor, job_data)
                newly_saved_count += 1
                logger.info(f"  -> Đã lưu: {job_title[:50]}...")

            except Exception as e:
                logger.warning(f"Lỗi khi xử lý một job card: {e}")
                continue

        db_conn.commit()
        logger.info(f"[{SOURCE_NAME.upper()}] Hoàn thành trang {page}. Tìm thấy {len(job_card_elements)} tin. Đã lưu {newly_saved_count} tin mới.")
        write_last_page(SOURCE_NAME, page, logger)
        return "continue", old_job_count

    except TimeoutException:
        logger.warning(f"Không tìm thấy 'block-job-list' trên trang {url} sau 20 giây.")
        return "stop", 0
    except Exception as e:
        logger.error(f"Lỗi khi xử lý trang {page}: {e}", exc_info=True)
        with open(FAILED_LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"{SOURCE_NAME}:{page}\n")
        return "error", 0
    finally:
        if driver:
            driver.quit()


def classify_it_role(title, tags):
    """Phân loại IT role dựa trên title và tags"""
    title_lower = title.lower()
    tags_lower = tags.lower() if tags else ""
    combined = title_lower + " " + tags_lower
    
    role_keywords = {
        "Backend Developer": ["backend", "back-end", "back end", "server-side"],
        "Frontend Developer": ["frontend", "front-end", "front end", "react", "vue", "angular"],
        "Fullstack Developer": ["fullstack", "full-stack", "full stack"],
        "Mobile Developer": ["mobile", "ios", "android", "flutter", "react native"],
        "DevOps Engineer": ["devops", "sre", "site reliability", "infrastructure"],
        "Data Engineer": ["data engineer", "etl", "data pipeline"],
        "Data Scientist": ["data scientist", "machine learning", "ml engineer", "ai engineer"],
        "Data Analyst": ["data analyst", "business analyst", "bi analyst"],
        "QA/Tester": ["qa", "tester", "quality assurance", "test engineer", "automation test"],
        "Security Engineer": ["security", "cybersecurity", "penetration", "infosec"],
        "Cloud Engineer": ["cloud", "aws", "azure", "gcp"],
        "Database Administrator": ["dba", "database admin"],
        "Network Engineer": ["network", "cisco", "firewall"],
        "System Administrator": ["sysadmin", "system admin", "linux admin"],
        "Project Manager": ["project manager", "pm", "scrum master"],
        "Product Manager": ["product manager", "product owner"],
        "UI/UX Designer": ["ui", "ux", "designer", "figma"],
        "Technical Lead": ["tech lead", "technical lead", "team lead"],
        "Solution Architect": ["architect", "solution architect"],
        "Software Engineer": ["software engineer", "developer", "programmer"]
    }
    
    for role, keywords in role_keywords.items():
        if any(kw in combined for kw in keywords):
            return role
    
    return "Other IT"

def extract_tech_stack(tags_list):
    """Tách programming languages và technologies từ tags"""
    programming_languages = [
        "Python", "Java", "JavaScript", "TypeScript", "C#", "C++", "C", "Go", "Golang",
        "Ruby", "PHP", "Swift", "Kotlin", "Rust", "Scala", "R", "Perl", "Dart",
        "Objective-C", "Shell", "Bash", "SQL", "HTML", "CSS", "SASS", "LESS"
    ]
    
    frameworks_and_tools = [
        "React", "Vue", "Angular", "Node.js", "Node", "Express", "Django", "Flask",
        "Spring", "Spring Boot", ".NET", "ASP.NET", "Laravel", "Rails", "Ruby on Rails",
        "Flutter", "React Native", "Docker", "Kubernetes", "K8s", "AWS", "Azure", "GCP",
        "MongoDB", "PostgreSQL", "MySQL", "Redis", "Elasticsearch", "Kafka",
        "Jenkins", "GitLab", "GitHub", "Terraform", "Ansible", "Linux", "Nginx",
        "GraphQL", "REST", "API", "Microservices", "CI/CD", "Agile", "Scrum"
    ]
    
    found_languages = []
    found_technologies = []
    
    for tag in tags_list:
        tag_lower = tag.lower()
        
        # Check programming languages
        for lang in programming_languages:
            if lang.lower() in tag_lower or tag_lower in lang.lower():
                if lang not in found_languages:
                    found_languages.append(lang)
                break
        else:
            # Check frameworks/tools
            for tech in frameworks_and_tools:
                if tech.lower() in tag_lower or tag_lower in tech.lower():
                    if tech not in found_technologies:
                        found_technologies.append(tech)
                    break
    
    return (
        ", ".join(found_languages) if found_languages else "N/A",
        ", ".join(found_technologies) if found_technologies else "N/A"
    )

def extract_city(location):
    """Trích xuất tên thành phố từ location"""
    if not location or location == "N/A":
        return "N/A"
    
    cities = {
        "Hà Nội": ["Hà Nội", "Ha Noi", "Hanoi"],
        "Hồ Chí Minh": ["Hồ Chí Minh", "Ho Chi Minh", "HCM", "TPHCM", "Sài Gòn"],
        "Đà Nẵng": ["Đà Nẵng", "Da Nang", "Danang"],
        "Cần Thơ": ["Cần Thơ", "Can Tho"],
        "Hải Phòng": ["Hải Phòng", "Hai Phong"],
        "Bình Dương": ["Bình Dương", "Binh Duong"],
        "Đồng Nai": ["Đồng Nai", "Dong Nai"],
        "Bắc Ninh": ["Bắc Ninh", "Bac Ninh"],
        "Hưng Yên": ["Hưng Yên", "Hung Yen"]
    }
    
    for city, variants in cities.items():
        if any(v.lower() in location.lower() for v in variants):
            return city
    
    return location.split(',')[0].strip() if ',' in location else location

# === CÁC HÀM ĐIỀU KHIỂN ===
def run_scrape_from_scratch(start_page, end_page, db_conn, db_cursor, logger, get_description=False):
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO TỪ TRANG {start_page} ĐẾN {end_page} ---")
    for page_num in range(start_page, end_page + 1):
        status, _ = scrape_single_page(page_num, db_conn, db_cursor, logger, get_description)
        if status == "stop":
            logger.info(f"Đã dừng ở trang {page_num} vì có vẻ đã hết dữ liệu.")
            break
        time.sleep(2)

def run_update_scrape(db_conn, db_cursor, logger):
    STOP_THRESHOLD = 20
    consecutive_old_pages = 0
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO CẬP NHẬT TIN MỚI ---")
    for page_num in range(1, 101):
        status, old_job_count_on_page = scrape_single_page(page_num, db_conn, db_cursor, logger)
        if status == "stop":
            break
        if status == "error":
            continue
        if old_job_count_on_page >= STOP_THRESHOLD:
            consecutive_old_pages += 1
        else:
            consecutive_old_pages = 0
        if consecutive_old_pages >= 2:
            logger.info(f"Đã gặp {consecutive_old_pages} trang liên tiếp có nhiều tin cũ. Dừng cào cập nhật.")
            break
        time.sleep(2)

def run_retry_failed_pages(db_conn, db_cursor, logger):
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO LẠI TRANG LỖI ---")
    pages_to_retry = []
    other_errors_to_keep = []
    try:
        if not os.path.exists(FAILED_LOG_FILE):
            logger.info(f"Không tìm thấy file log lỗi '{FAILED_LOG_FILE}'.")
            return
        with open(FAILED_LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(':', 1)
                if len(parts) == 2 and parts[0] == SOURCE_NAME:
                    pages_to_retry.append(int(parts[1]))
                else:
                    other_errors_to_keep.append(line)
        
        if not pages_to_retry:
            logger.info(f"[{SOURCE_NAME.upper()}] Không có trang nào bị lỗi cần chạy lại.")
            return

        with open(FAILED_LOG_FILE, 'w', encoding='utf-8') as f:
            for line in other_errors_to_keep:
                f.write(line + '\n')
        
        unique_pages = sorted(list(set(pages_to_retry)))
        logger.info(f"Tìm thấy {len(unique_pages)} trang bị lỗi. Bắt đầu chạy lại: {unique_pages}")
        for page_num in unique_pages:
            scrape_single_page(page_num, db_conn, db_cursor, logger)
            time.sleep(2)
    except Exception as e:
        logger.error(f"Lỗi khi xử lý file log lỗi: {e}")


if __name__ == "__main__":
    DATABASE_NAME = os.path.join(project_root, 'db', 'vietnamworks', 'it_jobs.db')
    main_logger = setup_logging()
    conn, cursor = setup_database(DATABASE_NAME)
    
    if conn and cursor:
        try:
            while True:
                print(f"\n--- Menu cào dữ liệu {SOURCE_NAME.upper()} ---")
                print("1. Cào theo khoảng trang")
                print("2. Cào cập nhật tin mới (dùng hàng ngày)")
                print("3. Chạy tiếp tục từ lần cuối")
                print("4. Chạy lại các trang đã bị lỗi")
                print("5. Cào theo khoảng trang (có lấy description)")
                print("6. Quay lại menu chính")
                choice = input("Lựa chọn của bạn: ")

                if choice == '1':
                    try:
                        start_page = int(input("Nhập trang bắt đầu (từ trang 1): "))
                        end_page = int(input("Nhập trang kết thúc: "))
                        if start_page > end_page or start_page < 1:
                            print("Lỗi: Số trang không hợp lệ.")
                            continue
                        run_scrape_from_scratch(start_page, end_page, conn, cursor, main_logger)
                    except ValueError:
                        print("Lỗi: Vui lòng nhập một số hợp lệ.")
                    break
                elif choice == '2':
                    run_update_scrape(conn, cursor, main_logger)
                    break
                elif choice == '3':
                    last_page = read_last_page(SOURCE_NAME, main_logger)
                    if last_page == 0:
                        print("Không tìm thấy tiến trình cũ. Vui lòng chạy lựa chọn '1' trước.")
                        continue
                    print(f"Trang cuối cùng đã cào thành công là: {last_page}")
                    try:
                        start_page = last_page + 1
                        end_page = int(input(f"Nhập trang kết thúc (bắt đầu từ {start_page}): "))
                        if start_page > end_page:
                            print("Lỗi: Trang kết thúc phải lớn hơn hoặc bằng trang bắt đầu.")
                            continue
                        run_scrape_from_scratch(start_page, end_page, conn, cursor, main_logger)
                    except ValueError:
                        print("Lỗi: Vui lòng nhập một số hợp lệ.")
                    break
                elif choice == '4':
                    run_retry_failed_pages(conn, cursor, main_logger)
                    break
                elif choice == '5':
                    try:
                        start_page = int(input("Nhập trang bắt đầu (từ trang 1): "))
                        end_page = int(input("Nhập trang kết thúc: "))
                        if start_page > end_page or start_page < 1:
                            print("Lỗi: Số trang không hợp lệ.")
                            continue
                        run_scrape_from_scratch(start_page, end_page, conn, cursor, main_logger, get_description=True)
                    except ValueError:
                        print("Lỗi: Vui lòng nhập một số hợp lệ.")
                    break
                elif choice == '6':
                    break
                else:
                    print("Lựa chọn không hợp lệ.")
        finally:
            conn.close()
            print(f"\n--- Đã đóng kết nối database. Hoàn tất tác vụ {SOURCE_NAME.upper()} ---")
