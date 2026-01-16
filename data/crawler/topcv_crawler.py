# File: crawler/topcv_crawler.py
import time
import logging
import os
import sys
from bs4 import BeautifulSoup

# --- SELENIUM IMPORTS ---
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)
from database_manager import setup_database, save_job_to_db  # noqa: E402

# Thư mục gốc của code (ngoài thư mục data)
code_root = os.path.dirname(project_root)
# Đường dẫn tuyệt đối cho các file log trong thư mục crawler
crawler_dir = os.path.dirname(os.path.abspath(__file__))
LAST_PAGE_FILE = os.path.join(crawler_dir, 'last_page.txt')
FAILED_LOG_FILE = os.path.join(crawler_dir, 'failed_pages.log')
SOURCE_NAME = 'topcv'

# --- CÁC HÀM SETUP VÀ GHI/ĐỌC FILE GIỮ NGUYÊN ---
def setup_logging():
    logger = logging.getLogger('topcv_scraper')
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
# --- HẾT PHẦN GIỮ NGUYÊN ---

# HÀM MỚI CHUYÊN DÙNG SELENIUM ĐỂ LẤY HTML "CHÍN"
def get_html_with_selenium(url, logger):
    driver = None
    try:
        options = webdriver.ChromeOptions()
        # options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--log-level=3')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        
        driver = webdriver.Chrome(options=options)
        driver.get(url)
        
        # Chờ cho ít nhất một job item xuất hiện
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "job-item-search-result"))
        )
        time.sleep(2) # Chờ thêm 2s để các script tooltip chạy xong
        
        return driver.page_source
    except TimeoutException:
        logger.warning(f"Selenium không tìm thấy 'job-item-search-result' trên trang {url} sau 20 giây.")
        return None
    except Exception as e:
        logger.error(f"Selenium gặp lỗi khi lấy URL {url}: {e}")
        return "error"
    finally:
        if driver:
            driver.quit()

# HÀM CHÍNH ĐƯỢC NÂNG CẤP ĐỂ DÙNG SELENIUM
def scrape_single_page(page, db_conn, db_cursor, logger):
    url = f"https://www.topcv.vn/tim-viec-lam-cong-nghe-thong-tin-cr257?type_keyword=1&category_family=r257&page={page}"
    logger.info(f"[{SOURCE_NAME.upper()}] Bắt đầu cào trang {page} bằng Selenium...")
    
    html_content = get_html_with_selenium(url, logger)

    if html_content is None: return False, 0
    if html_content == "error":
        with open(FAILED_LOG_FILE, 'a', encoding='utf-8') as f: f.write(f"{SOURCE_NAME}:{page}\n")
        return False, 0
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        job_items = soup.find_all('div', class_='job-item-search-result')
        
        if not job_items and page > 1:
            logger.warning(f"Không tìm thấy tin tuyển dụng nào trên trang {page}. Có thể đã hết trang.")
            return False, 0
            
        old_job_count = 0
        initial_changes = db_conn.total_changes
        for job in job_items:
            job_id = job.get('data-job-id', None)
            if not job_id: continue
            
            formatted_job_id = f"topcv_{job_id}"
            db_cursor.execute("SELECT 1 FROM jobs WHERE JobID = ?", (formatted_job_id,))
            if db_cursor.fetchone():
                old_job_count += 1
                continue

            # === LOGIC LẤY TAGS MỚI ===
            all_tags = []
            tag_container = job.find('div', class_='tag')
            if tag_container:
                # 1. Lấy tag từ thẻ <a>
                a_tags = tag_container.find_all('a', class_='item-tag')
                all_tags.extend([tag.get_text(strip=True) for tag in a_tags])
                
                # 2. Lấy tag từ tooltip (data-original-title)
                span_tags = tag_container.find_all('span', attrs={'data-original-title': True})
                for span in span_tags:
                    tooltip_text = span.get('data-original-title')
                    if tooltip_text:
                        # Tách các tag trong tooltip và thêm vào danh sách
                        # Ví dụ: "Tuổi 25 - 35"
                        all_tags.append(tooltip_text.strip())
            
            tags_string = ', '.join(filter(None, all_tags)) if all_tags else "N/A"
            # === HẾT LOGIC MỚI ===

            title_tag = job.find('h3', class_='title')
            job_title_span = title_tag.find('a').find('span') if title_tag and title_tag.find('a') else None
            post_date_tag = job.find('label', class_='label-update')
            post_date = post_date_tag.get_text(strip=True).replace("Đăng", "").strip() if post_date_tag else "N/A"
            
            job_data = {
                "JobID": formatted_job_id,
                "Title": job_title_span.get_text(strip=True) if job_title_span else "N/A",
                "Company": (job.find('span', class_='company-name').get_text(strip=True) if job.find('span', class_='company-name') else "N/A"),
                "Salary": (job.find('label', class_='title-salary').get_text(strip=True) if job.find('label', class_='title-salary') else "Thỏa thuận"),
                "Location": (job.find('span', class_='city-text').get_text(strip=True) if job.find('span', class_='city-text') else "N/A"),
                "Experience": (job.find('label', class_='exp').get_text(strip=True) if job.find('label', class_='exp') else "Không yêu cầu"),
                "PostDate": post_date,
                "Tags": tags_string,
                "Link": (title_tag.find('a')['href'] if title_tag and title_tag.find('a') else "N/A"),
                "ScrapeDate": time.strftime('%Y-%m-%d %H:%M:%S'),
                "Source": "TopCV"
            }
            save_job_to_db(db_cursor, job_data)
        
        db_conn.commit()
        newly_saved = db_conn.total_changes - initial_changes
        logger.info(f"[{SOURCE_NAME.upper()}] Hoàn thành trang {page}. Tìm thấy {len(job_items)} tin. Đã lưu {newly_saved} tin mới.")
        write_last_page(SOURCE_NAME, page, logger)
        return True, old_job_count

    except Exception as e:
        logger.error(f"[{SOURCE_NAME.upper()}] LỖI khi xử lý HTML trang {page}: {e}", exc_info=True)
        with open(FAILED_LOG_FILE, 'a', encoding='utf-8') as f: f.write(f"{SOURCE_NAME}:{page}\n")
        return False, 0


# --- CÁC HÀM ĐIỀU KHIỂN VÀ __main__ GIỮ NGUYÊN ---
def run_scrape_from_scratch(start_page, end_page, db_conn, db_cursor, logger):
    logger.info(f"--- [TopCV] BẮT ĐẦU CHẾ ĐỘ: CÀO TỪ TRANG {start_page} ĐẾN {end_page} ---")
    for page_num in range(start_page, end_page + 1):
        success, _ = scrape_single_page(page_num, db_conn, db_cursor, logger)
        if not success:
            logger.warning(f"Dừng lại ở trang {page_num} do có lỗi hoặc hết dữ liệu.")
            break
        time.sleep(1)

def run_update_scrape(db_conn, db_cursor, logger):
    STOP_THRESHOLD = 20
    consecutive_old_pages = 0
    logger.info(f"--- [TopCV] BẮT ĐẦU CHẾ ĐỘ: CÀO CẬP NHẬT TIN MỚI ---")
    for page_num in range(1, 101):
        success, old_job_count_on_page = scrape_single_page(page_num, db_conn, db_cursor, logger)
        if not success:
            break
        if old_job_count_on_page >= STOP_THRESHOLD:
            consecutive_old_pages += 1
        else:
            consecutive_old_pages = 0
        if consecutive_old_pages >= 2:
            logger.info(f"Đã gặp {consecutive_old_pages} trang liên tiếp có nhiều tin cũ. Dừng cào cập nhật.")
            break
        time.sleep(1)

def run_retry_failed_pages(db_conn, db_cursor, logger):
    logger.info("--- [TopCV] BẮT ĐẦU CHẾ ĐỘ: CÀO LẠI TRANG LỖI ---")
    pages_to_retry = []
    other_errors_to_keep = []
    try:
        if not os.path.exists(FAILED_LOG_FILE):
             logger.info(f"Không tìm thấy file log lỗi '{FAILED_LOG_FILE}'.")
             return
        with open(FAILED_LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                parts = line.split(':', 1)
                if len(parts) == 2 and parts[0] == SOURCE_NAME:
                    pages_to_retry.append(int(parts[1]))
                else:
                    other_errors_to_keep.append(line)
        
        if not pages_to_retry:
            logger.info(f"[TopCV] Không có trang nào bị lỗi cần chạy lại cho {SOURCE_NAME}.")
            return
            
        with open(FAILED_LOG_FILE, 'w', encoding='utf-8') as f:
            for line in other_errors_to_keep: f.write(line + '\n')
            
        logger.info(f"Tìm thấy {len(pages_to_retry)} trang bị lỗi. Bắt đầu chạy lại: {pages_to_retry}")
        for page_num in pages_to_retry:
            scrape_single_page(page_num, db_conn, db_cursor, logger)
            time.sleep(1)
    except Exception as e:
        logger.error(f"Lỗi khi xử lý file log lỗi: {e}")

if __name__ == "__main__":
    DATABASE_NAME = os.path.join(project_root, 'db', 'topcv', 'it_jobs.db')
    main_logger = setup_logging()
    conn, cursor = setup_database(DATABASE_NAME)
    
    if conn and cursor:
        try:
            while True:
                print("\n--- Menu cào dữ liệu TopCV ---")
                print("1. Cào theo khoảng trang")
                print("2. Cào cập nhật tin mới (dùng hàng ngày)")
                print("3. Chạy tiếp tục từ lần cuối")
                print("4. Chạy lại các trang đã bị lỗi")
                print("5. Quay lại menu chính")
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
                    print(f"Trang cuối cùng của TopCV đã cào thành công là: {last_page}")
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
                    break
                else:
                    print("Lựa chọn không hợp lệ.")
        finally:
            conn.close()
    print("--- Hoàn tất tác vụ TopCV ---")