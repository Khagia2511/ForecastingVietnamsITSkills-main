# File: crawler/vlance_crawler.py
import time
import logging
import os
import sys
import json
from bs4 import BeautifulSoup
import re
import requests
import random

# --- SELENIUM IMPORTS (fallback) ---
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.service import Service as ChromeService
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
LAST_PAGE_FILE = os.path.join(crawler_dir, "last_page.txt")
FAILED_LOG_FILE = os.path.join(crawler_dir, "failed_pages.log")
SOURCE_NAME = "vlance"


def setup_logging():
    logger = logging.getLogger(f"{SOURCE_NAME}_scraper")
    logger.setLevel(logging.INFO)
    if logger.hasHandlers():
        logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    scraper_log_path = os.path.join(project_root, "scraper.log")
    file_handler = logging.FileHandler(scraper_log_path, mode="a", encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


def parse_bid_count(bid_text):
    """
    Parse bid count từ text.
    Ví dụ: "0 chào giá" -> 0, "5 chào giá" -> 5
    """
    if not bid_text:
        return None
    try:
        # Tìm số trong text
        match = re.search(r"(\d+)\s*chào giá", bid_text)
        if match:
            return int(match.group(1))
    except (ValueError, AttributeError):
        pass
    return None


def write_last_page(source, page_num, logger):
    progress = {}
    try:
        if os.path.exists(LAST_PAGE_FILE):
            with open(LAST_PAGE_FILE, "r") as f:
                for line in f:
                    if ":" in line:
                        key, value = line.strip().split(":", 1)
                        progress[key] = int(value)
        progress[source] = page_num
        with open(LAST_PAGE_FILE, "w") as f:
            for key, value in progress.items():
                f.write(f"{key}:{value}\n")
    except Exception as e:
        logger.error(f"Không thể ghi vào file lưu tiến trình '{LAST_PAGE_FILE}': {e}")


def read_last_page(source, logger):
    try:
        if os.path.exists(LAST_PAGE_FILE):
            with open(LAST_PAGE_FILE, "r") as f:
                for line in f:
                    if ":" in line:
                        key, value = line.strip().split(":", 1)
                        if key == source:
                            return int(value)
    except Exception as e:
        logger.error(f"Không thể đọc file lưu tiến trình '{LAST_PAGE_FILE}': {e}")
    return 0


def get_selenium_driver(logger):
    """Khởi tạo WebDriver."""
    driver = None
    try:
        # Tìm chromedriver.exe ở thư mục gốc (ngoài thư mục data)
        chromedriver_path = os.path.join(code_root, "chromedriver.exe")
        if not os.path.exists(chromedriver_path):
            logger.error(
                f"LỖI: Không tìm thấy 'chromedriver.exe' tại '{chromedriver_path}'. Đặt file này ở thư mục gốc của project."
            )
            return None

        brave_path = (
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
        )
        if not os.path.exists(brave_path):
            logger.error(f"LỖI: Không tìm thấy trình duyệt Brave tại: {brave_path}")
            return None

        options = webdriver.ChromeOptions()
        options.binary_location = brave_path
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--log-level=3")
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36"
        )
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        options.add_experimental_option("excludeSwitches", ["enable-automation"])

        service = ChromeService(executable_path=chromedriver_path)
        driver = webdriver.Chrome(service=service, options=options)
        logger.info("Đã khởi tạo WebDriver thành công.")
        return driver

    except WebDriverException as e:
        logger.error(f"LỖI WebDriverException khi khởi tạo driver: {e}")
        if driver:
            driver.quit()
        return None
    except Exception as e:
        logger.error(f"Lỗi không xác định khi khởi tạo Selenium WebDriver: {e}")
        if driver:
            driver.quit()
        return None


# User-Agents pool để rotate
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]

# Global session để giữ cookies
_session = None


def get_session(logger):
    """Lấy hoặc tạo requests session với cookies persistence."""
    global _session
    if _session is None:
        _session = requests.Session()
        # Set default headers
        _session.headers.update(
            {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Cache-Control": "max-age=0",
            }
        )
        logger.debug("Đã tạo requests session mới")
    return _session


def reset_session(logger):
    """Reset session để tạo session mới (khi bị chặn)."""
    global _session
    if _session:
        _session.close()
    _session = None
    logger.info("Đã reset requests session")


def get_html_with_requests(url, logger, referer=None):
    """Lấy HTML từ URL bằng requests với session management và anti-detection.

    Args:
        url: URL cần lấy
        logger: Logger instance
        referer: Referer URL (để giống browser navigation)
    """
    session = get_session(logger)

    # Rotate User-Agent
    user_agent = random.choice(USER_AGENTS)

    headers = {
        "User-Agent": user_agent,
    }

    # Thêm Referer nếu có (giống browser navigation)
    if referer:
        headers["Referer"] = referer

    try:
        # Random delay nhỏ trước request (0.5-2 giây)
        time.sleep(random.uniform(0.5, 2.0))

        response = session.get(url, headers=headers, timeout=15, allow_redirects=True)

        # Kiểm tra status code
        if response.status_code == 403:
            logger.warning(f"[{SOURCE_NAME.upper()}] Bị chặn 403, reset session...")
            reset_session(logger)
            return None

        response.raise_for_status()
        response.encoding = response.apparent_encoding or "utf-8"
        return response.text
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 403:
            logger.warning(
                f"[{SOURCE_NAME.upper()}] HTTP 403 Forbidden, reset session..."
            )
            reset_session(logger)
        logger.error(f"Lỗi HTTP khi lấy {url}: {e}")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Lỗi khi dùng requests để lấy {url}: {e}")
        return None


def detect_bot_block(html_content, logger):
    """Phát hiện xem có bị chặn bot hay không từ HTML content."""
    try:
        if not html_content:
            return False

        content_lower = html_content.lower()

        # Các dấu hiệu bot detection
        bot_indicators = [
            "captcha",
            "robot",
            "bot",
            "bị chặn",
            "access denied",
            "blocked",
            "403",
            "cloudflare",
            "checking your browser",
            "please wait",
            "vui lòng đợi",
            "xác thực",
        ]

        for indicator in bot_indicators:
            if indicator in content_lower:
                logger.warning(
                    f"[{SOURCE_NAME.upper()}] Phát hiện dấu hiệu bot detection: {indicator}"
                )
                return True

        return False
    except Exception as e:
        logger.error(f"Lỗi khi kiểm tra bot detection: {e}")
        return False


def detect_bot_block_selenium(driver, logger):
    """Phát hiện xem có bị chặn bot hay không (dành cho Selenium)."""
    try:
        page_source = driver.page_source.lower()
        page_title = driver.title.lower()

        # Các dấu hiệu bot detection
        bot_indicators = [
            "captcha",
            "robot",
            "bot",
            "bị chặn",
            "access denied",
            "blocked",
            "403",
            "cloudflare",
            "checking your browser",
            "please wait",
            "vui lòng đợi",
            "xác thực",
        ]

        for indicator in bot_indicators:
            if indicator in page_source or indicator in page_title:
                logger.warning(
                    f"[{SOURCE_NAME.upper()}] Phát hiện dấu hiệu bot detection: {indicator}"
                )
                return True

        # Kiểm tra URL redirect bất thường
        current_url = driver.current_url.lower()
        if "error" in current_url or "block" in current_url:
            logger.warning(
                f"[{SOURCE_NAME.upper()}] URL có dấu hiệu bị chặn: {current_url}"
            )
            return True

        return False
    except Exception as e:
        logger.error(f"Lỗi khi kiểm tra bot detection: {e}")
        return False


def scrape_single_page(page, db_conn, db_cursor, logger, driver=None):
    """Cào một trang của VLance."""
    base_url = (
        "https://www.vlance.vn/viec-lam-freelance/cpath_cac-cong-viec-it-va-lap-trinh"
    )
    if page == 1:
        url = base_url
    else:
        url = f"{base_url}_page_{page}"

    logger.info(f"[{SOURCE_NAME.upper()}] Bắt đầu cào trang {page}...")

    html_content = None
    need_to_close_driver = False

    try:
        # Nếu không có driver được truyền vào, tạo mới
        if driver is None:
            driver = get_selenium_driver(logger)
            if not driver:
                logger.error("Không thể khởi tạo WebDriver. Dừng lại.")
                with open(FAILED_LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(f"{SOURCE_NAME}:{page}\n")
                return False, 0, None
            need_to_close_driver = True

        driver.get(url)
        time.sleep(3)

        # Chờ các job items xuất hiện
        element_found = False
        wait_selectors = [
            (By.CSS_SELECTOR, "div.row-result"),
            (By.CSS_SELECTOR, "[class*='project']"),
            (By.CSS_SELECTOR, "[class*='job']"),
            (By.CSS_SELECTOR, "[class*='card']"),
            (By.CSS_SELECTOR, "[class*='item']"),
            (By.TAG_NAME, "article"),
        ]

        for selector_type, selector_value in wait_selectors:
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((selector_type, selector_value))
                )
                element_found = True
                logger.debug(
                    f"[{SOURCE_NAME.upper()}] Đã tìm thấy element với selector: {selector_value}"
                )
                break
            except TimeoutException:
                continue

        if not element_found:
            logger.warning(
                f"[{SOURCE_NAME.upper()}] Timeout khi chờ trang {page} tải. Vẫn tiếp tục..."
            )

        html_content = driver.page_source

    except Exception as e:
        logger.error(f"Lỗi khi dùng WebDriver cho trang {page}: {e}")
        if driver and need_to_close_driver:
            driver.quit()
        with open(FAILED_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{SOURCE_NAME}:{page}\n")
        return False, 0, None

    # Parse HTML với BeautifulSoup
    if not html_content:
        logger.error(f"[{SOURCE_NAME.upper()}] Không thể lấy HTML từ trang {page}")
        if driver and need_to_close_driver:
            driver.quit()
        return False, 0, None

    soup = BeautifulSoup(html_content, "html.parser")

    # Tìm các job items - sử dụng selector cụ thể cho VLance
    job_items = soup.find_all("div", class_="row-result")

    if not job_items:
        # Fallback: thử tìm các container khác
        job_items = soup.find_all("div", class_=lambda x: x and "row-result" in x)

    if not job_items:
        # Thử tìm container có chứa class fr-info
        job_items = soup.find_all("div", class_="fr-info")

    logger.info(
        f"[{SOURCE_NAME.upper()}] Tìm thấy {len(job_items)} job items trên trang {page}"
    )

    if not job_items:
        logger.warning(
            f"[{SOURCE_NAME.upper()}] Không tìm thấy job items trên trang {page}. Kiểm tra lại selector."
        )
        # Lưu HTML để debug
        debug_file = f"debug_vlance_page_{page}.html"
        try:
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(html_content[:5000])  # Lưu 5000 ký tự đầu
            logger.info(f"Đã lưu HTML sample vào {debug_file} để debug")
        except Exception:
            pass
        if need_to_close_driver and driver:
            driver.quit()
        return False, 0, None

    old_job_count = 0
    newly_saved_count = 0
    initial_changes = db_conn.total_changes

    # Lọc và xử lý job items
    processed_job_ids = set()  # Tránh duplicate trong cùng một trang

    for job in job_items:
        try:
            # Extract Title và Link từ h3.fr-name > a
            title_elem = job.find("h3", class_="fr-name")
            if title_elem:
                link_elem = title_elem.find("a", href=True)
            else:
                link_elem = None

            if not link_elem:
                continue

            job_title = link_elem.get_text(strip=True)
            if not job_title or len(job_title) < 5:
                continue

            job_link = link_elem.get("href", "")
            if not job_link.startswith("http"):
                job_link = (
                    f"https://www.vlance.vn{job_link}"
                    if job_link.startswith("/")
                    else f"https://www.vlance.vn/{job_link}"
                    if job_link
                    else "N/A"
                )

            # Extract Job ID từ span.jobIdFetcher
            job_id = None
            job_id_elem = job.find("span", class_="jobIdFetcher")
            if job_id_elem:
                id_text = job_id_elem.get_text(strip=True)
                # Format: "ID: 89686"
                id_match = re.search(r"ID:\s*(\d+)", id_text)
                if id_match:
                    job_id = id_match.group(1)

            # Fallback: extract từ link nếu không tìm thấy
            if not job_id and job_link != "N/A":
                id_matches = [
                    re.search(r"/viec-lam/([^/]+)", job_link),
                    re.search(r"/(\d+)", job_link),
                ]
                for match in id_matches:
                    if match:
                        job_id = match.group(1)[:20]  # Giới hạn độ dài
                        break

            if not job_id:
                # Tạo ID từ title hash
                job_id = str(abs(hash(f"{job_title}{job_link}")))[:10]

            # Kiểm tra duplicate trong cùng trang
            if job_id in processed_job_ids:
                continue
            processed_job_ids.add(job_id)

            formatted_job_id = f"{SOURCE_NAME}_{job_id}"

            # Kiểm tra duplicate trong database
            db_cursor.execute("SELECT 1 FROM jobs WHERE JobID = ?", (formatted_job_id,))
            if db_cursor.fetchone():
                old_job_count += 1
                continue

            # Extract ClientURL từ div.fr-title > a[href*="/khach-hang"]
            # Lưu ý: Trang freelance không có "công ty", chỉ có "khách hàng" (client)
            client_url = "N/A"
            company_elem = job.find("div", class_="fr-title")
            if company_elem:
                # Tìm link có chứa "/khach-hang" trong href
                company_link = company_elem.find("a", href=re.compile(r"/khach-hang"))
                if company_link:
                    client_url = company_link.get("href", "N/A")
                    if client_url != "N/A" and not client_url.startswith("http"):
                        client_url = (
                            f"https://www.vlance.vn{client_url}"
                            if client_url.startswith("/")
                            else f"https://www.vlance.vn/{client_url}"
                        )
                else:
                    # Fallback: lấy link a đầu tiên
                    company_link = company_elem.find("a")
                    if company_link:
                        client_url = company_link.get("href", "N/A")
                        if client_url != "N/A" and not client_url.startswith("http"):
                            client_url = (
                                f"https://www.vlance.vn{client_url}"
                                if client_url.startswith("/")
                                else f"https://www.vlance.vn/{client_url}"
                            )

            # Extract Location từ span.location
            location_elem = job.find("span", class_="location")
            location = location_elem.get_text(strip=True) if location_elem else "N/A"

            # Extract Budget từ span.history-job (desktop hoặc mobile)
            budget_text = "Thỏa thuận"
            salary_elem = job.find("span", class_="history-job")
            if salary_elem:
                budget_text = salary_elem.get_text(strip=True)

            # Extract Tags/Skills từ div.skill-list > span > a
            tags_list = []
            skill_list_elem = job.find("div", class_="skill-list")
            if skill_list_elem:
                # Lấy tất cả các tag <a> trong skill-list
                skill_tags = skill_list_elem.find_all("a", href=True)
                for tag in skill_tags:
                    tag_text = tag.get_text(strip=True)
                    if tag_text:
                        tags_list.append(tag_text)

            # Extract Bid Count từ div.number_bid > span
            bid_count = None
            bid_elem = job.find("div", class_="number_bid")
            if bid_elem:
                bid_span = bid_elem.find("span")
                if bid_span:
                    bid_text = bid_span.get_text(strip=True)
                    bid_count = parse_bid_count(bid_text)

            # Extract Deadline Text từ div.remain
            deadline_text = "N/A"
            remain_elem = job.find("div", class_="remain")
            if remain_elem:
                remain_text = remain_elem.get_text(strip=True)
                # Format: "Hạn nhận hồ sơ: 6 ngày 23 giờ"
                if remain_text:
                    deadline_text = remain_text.strip()

            # Extract Job Description từ div.fr-service
            job_description = "N/A"
            desc_elem = job.find("div", class_="fr-service")
            if desc_elem:
                desc_text = desc_elem.get_text(strip=True)
                # Loại bỏ "Xem thêm" nếu có
                desc_text = desc_text.replace("Xem thêm", "").strip()
                if desc_text:
                    job_description = desc_text

            # Extract Job Type từ span.parttime-tag
            job_type = "N/A"
            job_type_elem = job.find("span", class_="parttime-tag")
            if job_type_elem:
                job_type = job_type_elem.get_text(strip=True)
            # Cũng có thể là "Dự án" hoặc các loại khác
            if job_type == "N/A":
                # Kiểm tra label-new có thể là "Mới"
                new_tag = job.find("span", class_="label-new")
                if new_tag:
                    job_type = "Mới"

            # Lưu Skills dưới dạng JSON string
            skills_json = json.dumps(tags_list) if tags_list else "[]"

            # Lưu vào database với schema tối giản cho VLance (chỉ các cột quan trọng)
            job_data = {
                "JobID": formatted_job_id,
                "Title": job_title,
                "Link": job_link,
                "JobDescription": job_description,
                "JobType": job_type,
                "Location": location,
                "Skills": skills_json,  # Lưu dạng JSON
                "BudgetText": budget_text,
                "BidCount": bid_count,
                "DeadlineText": deadline_text,
                "ClientURL": client_url,
                "ScrapeDate": time.strftime("%Y-%m-%d %H:%M:%S"),
                "Source": "VLance",
            }
            save_job_to_db(db_cursor, job_data, source="vlance")
            newly_saved_count += 1

        except Exception as e:
            logger.error(f"Lỗi khi xử lý một job item trên trang {page}: {e}")
            continue

    # Commit DB sau mỗi trang
    db_conn.commit()
    newly_saved = db_conn.total_changes - initial_changes
    logger.info(
        f"[{SOURCE_NAME.upper()}] Hoàn thành trang {page}. Tìm thấy {len(job_items)} items. Đã lưu {newly_saved} tin mới ({old_job_count} tin cũ)."
    )
    write_last_page(SOURCE_NAME, page, logger)

    # Trả về driver để tái sử dụng, chỉ đóng nếu là driver được tạo trong hàm này
    if need_to_close_driver:
        return True, old_job_count, None  # Không trả về driver nếu cần đóng
    else:
        return True, old_job_count, driver  # Trả về driver để tái sử dụng


def run_scrape_from_scratch(start_page, end_page, db_conn, db_cursor, logger):
    """Cào từ trang start_page đến end_page với tái sử dụng WebDriver (20 trang/driver)."""
    logger.info(
        f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO TỪ TRANG {start_page} ĐẾN {end_page} ---"
    )

    driver = None
    pages_per_driver = 25
    current_batch_start = start_page

    try:
        while current_batch_start <= end_page:
            # Tạo driver mới cho mỗi batch 20 trang
            driver = get_selenium_driver(logger)
            if not driver:
                logger.error("Không thể khởi tạo WebDriver. Dừng lại.")
                break

            current_batch_end = min(
                current_batch_start + pages_per_driver - 1, end_page
            )
            logger.info(
                f"[{SOURCE_NAME.upper()}] Tạo WebDriver mới cho batch: trang {current_batch_start} - {current_batch_end}"
            )

            for page_num in range(current_batch_start, current_batch_end + 1):
                success, _, driver = scrape_single_page(
                    page_num, db_conn, db_cursor, logger, driver=driver
                )

                if not success:
                    logger.warning(
                        f"Dừng lại ở trang {page_num} do có lỗi hoặc hết dữ liệu."
                    )
                    if driver:
                        driver.quit()
                        driver = None
                    return

                time.sleep(2)  # Delay giữa các trang

            # Đóng driver sau mỗi batch 20 trang
            if driver:
                logger.info(
                    f"[{SOURCE_NAME.upper()}] Hoàn thành batch {current_batch_start}-{current_batch_end}. Đóng WebDriver."
                )
                driver.quit()
                driver = None

            current_batch_start = current_batch_end + 1

            # Nghỉ ngắn giữa các batch
            if current_batch_start <= end_page:
                time.sleep(2)

    except Exception as e:
        logger.error(f"Lỗi trong run_scrape_from_scratch: {e}", exc_info=True)
    finally:
        if driver:
            driver.quit()


def run_update_scrape(db_conn, db_cursor, logger):
    """Cào cập nhật tin mới (từ trang 1) với tái sử dụng WebDriver (20 trang/driver)."""
    STOP_THRESHOLD = 20
    consecutive_old_pages = 0
    pages_per_driver = 20
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO CẬP NHẬT TIN MỚI ---")

    driver = None
    page_num = 1

    try:
        while page_num <= 100:
            # Tạo driver mới cho mỗi batch 20 trang
            if driver is None:
                driver = get_selenium_driver(logger)
                if not driver:
                    logger.error("Không thể khởi tạo WebDriver. Dừng lại.")
                    break
                logger.info(
                    f"[{SOURCE_NAME.upper()}] Tạo WebDriver mới cho batch bắt đầu từ trang {page_num}"
                )

            success, old_job_count_on_page, driver = scrape_single_page(
                page_num, db_conn, db_cursor, logger, driver=driver
            )

            if not success:
                if driver:
                    driver.quit()
                    driver = None
                break

            if old_job_count_on_page >= STOP_THRESHOLD:
                consecutive_old_pages += 1
            else:
                consecutive_old_pages = 0

            if consecutive_old_pages >= 2:
                logger.info(
                    f"Đã gặp {consecutive_old_pages} trang liên tiếp có nhiều tin cũ. Dừng cào cập nhật."
                )
                break

            page_num += 1

            # Đóng và tạo driver mới sau mỗi 20 trang
            if page_num % pages_per_driver == 0:
                if driver:
                    logger.info(
                        f"[{SOURCE_NAME.upper()}] Hoàn thành batch. Đóng WebDriver."
                    )
                    driver.quit()
                    driver = None
                    time.sleep(2)  # Nghỉ ngắn giữa các batch
            else:
                time.sleep(1)  # Giảm delay giữa các trang

    except Exception as e:
        logger.error(f"Lỗi trong run_update_scrape: {e}", exc_info=True)
    finally:
        if driver:
            driver.quit()


def run_retry_failed_pages(db_conn, db_cursor, logger):
    """Chạy lại các trang đã bị lỗi."""
    logger.info(f"--- [{SOURCE_NAME.upper()}] BẮT ĐẦU CHẾ ĐỘ: CÀO LẠI TRANG LỖI ---")
    pages_to_retry = []
    other_errors_to_keep = []
    try:
        if not os.path.exists(FAILED_LOG_FILE):
            logger.info(f"Không tìm thấy file log lỗi '{FAILED_LOG_FILE}'.")
            return

        with open(FAILED_LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(":", 1)
                if len(parts) == 2 and parts[0] == SOURCE_NAME:
                    pages_to_retry.append(int(parts[1]))
                else:
                    other_errors_to_keep.append(line)

        if not pages_to_retry:
            logger.info(
                f"[{SOURCE_NAME.upper()}] Không có trang nào bị lỗi cần chạy lại."
            )
            return

        with open(FAILED_LOG_FILE, "w", encoding="utf-8") as f:
            for line in other_errors_to_keep:
                f.write(line + "\n")

        logger.info(
            f"Tìm thấy {len(pages_to_retry)} trang bị lỗi. Bắt đầu chạy lại: {pages_to_retry}"
        )
        for page_num in pages_to_retry:
            scrape_single_page(page_num, db_conn, db_cursor, logger)
            time.sleep(2)
    except Exception as e:
        logger.error(f"Lỗi khi xử lý file log lỗi: {e}")


if __name__ == "__main__":
    DATABASE_NAME = os.path.join(project_root, "db", "vlance", "it_jobs.db")
    main_logger = setup_logging()
    conn, cursor = setup_database(DATABASE_NAME, source="vlance")

    if conn and cursor:
        try:
            while True:
                print("\n--- Menu cào dữ liệu VLance ---")
                print("1. Cào theo khoảng trang")
                print("2. Cào cập nhật tin mới (dùng hàng ngày)")
                print("3. Chạy tiếp tục từ lần cuối")
                print("4. Chạy lại các trang đã bị lỗi")
                print("5. Quay lại menu chính")
                choice = input("Lựa chọn của bạn: ")

                if choice == "1":
                    try:
                        start_page = int(input("Nhập trang bắt đầu (từ trang 1): "))
                        end_page = int(input("Nhập trang kết thúc: "))
                        if start_page > end_page or start_page < 1:
                            print("Lỗi: Số trang không hợp lệ.")
                            continue
                        run_scrape_from_scratch(
                            start_page, end_page, conn, cursor, main_logger
                        )
                    except ValueError:
                        print("Lỗi: Vui lòng nhập một số hợp lệ.")
                    break
                elif choice == "2":
                    run_update_scrape(conn, cursor, main_logger)
                    break
                elif choice == "3":
                    last_page = read_last_page(SOURCE_NAME, main_logger)
                    if last_page == 0:
                        print("Không tìm thấy tiến trình cũ.")
                        continue
                    print(
                        f"Trang cuối cùng của VLance đã cào thành công là: {last_page}"
                    )
                    try:
                        start_page = last_page + 1
                        end_page = int(
                            input(f"Nhập trang kết thúc (bắt đầu từ {start_page}): ")
                        )
                        if start_page > end_page:
                            print(
                                "Lỗi: Trang kết thúc phải lớn hơn hoặc bằng trang bắt đầu."
                            )
                            continue
                        run_scrape_from_scratch(
                            start_page, end_page, conn, cursor, main_logger
                        )
                    except ValueError:
                        print("Lỗi: Vui lòng nhập một số hợp lệ.")
                    break
                elif choice == "4":
                    run_retry_failed_pages(conn, cursor, main_logger)
                    break
                elif choice == "5":
                    break
                else:
                    print("Lựa chọn không hợp lệ.")
        finally:
            conn.close()
    print("--- Hoàn tất tác vụ VLance ---")
