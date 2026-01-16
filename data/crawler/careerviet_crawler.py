# File: crawler/careerviet_crawler.py
import time
import logging
import os
import sys
from bs4 import BeautifulSoup
import re

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)
from database_manager import setup_database, save_job_to_db  # noqa: E402

crawler_dir = os.path.dirname(os.path.abspath(__file__))
LAST_PAGE_FILE = os.path.join(crawler_dir, 'last_page.txt')
FAILED_LOG_FILE = os.path.join(crawler_dir, 'failed_pages.log')
SOURCE_NAME = 'careerviet'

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
        logger.error(f"Không thể ghi file tiến trình: {e}")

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
        logger.error(f"Không thể đọc file tiến trình: {e}")
    return 0


def create_driver():
    """Tạo Chrome driver tối ưu tốc độ"""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--log-level=3')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-infobars')
    options.add_argument('--disable-notifications')
    options.add_argument('--blink-settings=imagesEnabled=false')  # Tắt load ảnh
    options.add_argument('--window-size=1920,1080')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.page_load_strategy = 'eager'  # Không chờ load hết trang
    return webdriver.Chrome(options=options)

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
        "Software Engineer": ["software engineer", "developer", "programmer", "lập trình"]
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
        for lang in programming_languages:
            if lang.lower() in tag_lower or tag_lower in lang.lower():
                if lang not in found_languages:
                    found_languages.append(lang)
                break
        else:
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


def scrape_job_detail(driver, job_url, logger):
    """Vào trang chi tiết job để lấy description"""
    try:
        driver.get(job_url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.job-detail, div.bg-blue"))
        )
        time.sleep(2)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        description = ""
        
        # Tìm phần mô tả công việc
        desc_section = soup.find('div', class_='job-description') or soup.find('div', class_='detail-row')
        if desc_section:
            description = desc_section.get_text(strip=True)[:2000]
        
        return description if description else "N/A"
    except Exception as e:
        logger.warning(f"Không lấy được description từ {job_url}: {e}")
        return "N/A"

def scrape_single_page(page, db_conn, db_cursor, logger, get_description=False):
    if page == 1:
        url = "https://careerviet.vn/viec-lam/cntt-phan-cung-mang-cntt-phan-mem-c63,1-vi.html"
    else:
        url = f"https://careerviet.vn/viec-lam/cntt-phan-cung-mang-cntt-phan-mem-c63,1-trang-{page}-vi.html"
    
    logger.info(f"[{SOURCE_NAME.upper()}] Bắt đầu cào trang {page}...")
    
    driver = None
    try:
        driver = create_driver()
        driver.set_page_load_timeout(15)
        driver.get(url)
        
        # Chờ job items load - giảm timeout
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "job-item"))
        )
        
        # Cuộn nhanh 1 lần
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.5)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        job_items = soup.find_all('div', class_='job-item')
        
        if not job_items:
            logger.warning(f"Không tìm thấy tin tuyển dụng nào trên trang {page}.")
            return "stop", 0
        
        newly_saved_count = 0
        old_job_count = 0
        
        for job in job_items:
            try:
                title_tag = job.find('a', class_='job_link')
                if not title_tag:
                    continue
                
                job_id = title_tag.get('data-id')
                if not job_id:
                    continue
                
                formatted_job_id = f"{SOURCE_NAME}_{job_id}"
                
                db_cursor.execute("SELECT 1 FROM jobs WHERE JobID = ?", (formatted_job_id,))
                if db_cursor.fetchone():
                    old_job_count += 1
                    continue
                
                job_link = title_tag.get('href', "N/A")
                if not job_link.startswith('http'):
                    job_link = "https://careerviet.vn" + job_link
                
                job_title = title_tag.get('title', "N/A")
                
                company_tag = job.find('a', class_='company-name')
                company_name = company_tag.get_text(strip=True) if company_tag else "N/A"
                
                company_image_url = "N/A"
                img_tag = job.find('img', class_='lazy-img') or job.find('img')
                if img_tag:
                    src = img_tag.get('data-src') or img_tag.get('src', '')
                    if src and 'careerviet' in src:
                        company_image_url = src
                
                salary_tag = job.find('div', class_='salary')
                salary = salary_tag.get_text(strip=True).replace('Lương: ', '') if salary_tag else "N/A"
                
                location_tag = job.find('div', class_='location')
                locations = ', '.join([li.get_text(strip=True) for li in location_tag.find_all('li')]) if location_tag else "N/A"
                
                time_tag = job.find('div', class_='time')
                update_date = "N/A"
                if time_tag:
                    for li in time_tag.find_all('li'):
                        if "Cập nhật" in li.get_text():
                            time_elm = li.find('time')
                            update_date = time_elm.get_text(strip=True) if time_elm else "N/A"
                            break
                
                welfare_tags = job.find('ul', class_='welfare')
                tags_list = [li.get_text(strip=True) for li in welfare_tags.find_all('li')] if welfare_tags else []
                tags = ', '.join(tags_list) if tags_list else "N/A"
                
                it_role_type = classify_it_role(job_title, tags)
                main_languages, key_technologies = extract_tech_stack(tags_list + [job_title])
                
                job_data = {
                    "JobID": formatted_job_id,
                    "Title": job_title,
                    "Company": company_name,
                    "CompanyImageURL": company_image_url,
                    "Salary": salary,
                    "Location": locations,
                    "City": extract_city(locations),
                    "Experience": "N/A",
                    "Description": "N/A",
                    "PostDate": update_date,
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
                
            except Exception as e:
                continue
        
        db_conn.commit()
        logger.info(f"[{SOURCE_NAME.upper()}] Trang {page}: {len(job_items)} tin, lưu {newly_saved_count} mới, {old_job_count} cũ.")
        write_last_page(SOURCE_NAME, page, logger)
        return "continue", old_job_count
    
    except TimeoutException:
        logger.warning(f"Timeout trang {page}.")
        return "error", 0
    except Exception as e:
        logger.error(f"Lỗi trang {page}: {e}")
        with open(FAILED_LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"{SOURCE_NAME}:{page}\n")
        return "error", 0
    finally:
        if driver:
            driver.quit()


# === CÁC HÀM ĐIỀU KHIỂN ===
def run_scrape_from_scratch(start_page, end_page, db_conn, db_cursor, logger, get_description=False):
    logger.info(f"--- [{SOURCE_NAME.upper()}] CÀO TỪ TRANG {start_page} ĐẾN {end_page} ---")
    for page_num in range(start_page, end_page + 1):
        status, _ = scrape_single_page(page_num, db_conn, db_cursor, logger, get_description)
        if status == "stop":
            logger.info(f"Dừng ở trang {page_num} - hết dữ liệu.")
            break
        time.sleep(0.5)  # Giảm delay

def run_update_scrape(db_conn, db_cursor, logger):
    STOP_THRESHOLD = 15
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
            logger.info(f"Đã gặp {consecutive_old_pages} trang liên tiếp có nhiều tin cũ. Dừng.")
            break
        time.sleep(2)

def run_retry_failed_pages(db_conn, db_cursor, logger):
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO LẠI TRANG LỖI ---")
    pages_to_retry = []
    other_errors_to_keep = []
    try:
        if not os.path.exists(FAILED_LOG_FILE):
            logger.info(f"Không tìm thấy file log lỗi.")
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
            logger.info(f"[{SOURCE_NAME.upper()}] Không có trang lỗi nào.")
            return
        
        with open(FAILED_LOG_FILE, 'w', encoding='utf-8') as f:
            for line in other_errors_to_keep:
                f.write(line + '\n')
        
        unique_pages = sorted(list(set(pages_to_retry)))
        logger.info(f"Tìm thấy {len(unique_pages)} trang lỗi. Bắt đầu chạy lại: {unique_pages}")
        for page_num in unique_pages:
            scrape_single_page(page_num, db_conn, db_cursor, logger)
            time.sleep(2)
    except Exception as e:
        logger.error(f"Lỗi khi xử lý file log lỗi: {e}")


if __name__ == "__main__":
    DATABASE_NAME = os.path.join(project_root, 'db', 'careerviet', 'it_jobs.db')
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
                        print("Không tìm thấy tiến trình cũ.")
                        continue
                    print(f"Trang cuối cùng đã cào: {last_page}")
                    try:
                        start_page = last_page + 1
                        end_page = int(input(f"Nhập trang kết thúc (bắt đầu từ {start_page}): "))
                        if start_page > end_page:
                            print("Lỗi: Trang kết thúc phải >= trang bắt đầu.")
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
