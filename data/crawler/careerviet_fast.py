# File: crawler/careerviet_fast.py - SUPER FAST với requests
import time
import logging
import os
import sys
import concurrent.futures
import requests
from bs4 import BeautifulSoup
import sqlite3

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_NAME = 'careerviet'
DB_PATH = os.path.join(project_root, 'db', 'careerviet', 'it_jobs.db')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger()

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml',
    'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
}

def classify_it_role(title, tags):
    combined = (title + " " + (tags or "")).lower()
    roles = {
        "Backend Developer": ["backend", "back-end"],
        "Frontend Developer": ["frontend", "front-end", "react", "vue", "angular"],
        "Fullstack Developer": ["fullstack", "full-stack", "full stack"],
        "Mobile Developer": ["mobile", "ios", "android", "flutter"],
        "DevOps Engineer": ["devops", "sre", "infrastructure"],
        "Data Engineer": ["data engineer", "etl"],
        "Data Scientist": ["data scientist", "machine learning", "ml", "ai"],
        "QA/Tester": ["qa", "tester", "test"],
        "Software Engineer": ["software", "developer", "lập trình"]
    }
    for role, kws in roles.items():
        if any(k in combined for k in kws): return role
    return "Other IT"

def extract_city(loc):
    if not loc: return "N/A"
    for c in ["Hà Nội", "Hồ Chí Minh", "Đà Nẵng", "Cần Thơ", "Hải Phòng", "Bình Dương"]:
        if c.lower() in loc.lower(): return c
    return loc.split(',')[0].strip() if ',' in loc else loc

def scrape_page(page):
    url = "https://careerviet.vn/viec-lam/cntt-phan-cung-mang-cntt-phan-mem-c63,1-vi.html" if page == 1 else f"https://careerviet.vn/viec-lam/cntt-phan-cung-mang-cntt-phan-mem-c63,1-trang-{page}-vi.html"
    jobs = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            logger.warning(f"Trang {page}: HTTP {resp.status_code}")
            return page, []
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        for job in soup.find_all('div', class_='job-item'):
            try:
                title_tag = job.find('a', class_='job_link')
                if not title_tag: continue
                job_id = title_tag.get('data-id')
                if not job_id: continue
                
                job_link = title_tag.get('href', '')
                if not job_link.startswith('http'): job_link = "https://careerviet.vn" + job_link
                
                job_title = title_tag.get('title', 'N/A')
                company = job.find('a', class_='company-name')
                company = company.get_text(strip=True) if company else 'N/A'
                
                img = job.find('img')
                img_url = (img.get('data-src') or img.get('src', 'N/A')) if img else 'N/A'
                
                salary = job.find('div', class_='salary')
                salary = salary.get_text(strip=True).replace('Lương: ', '') if salary else 'N/A'
                
                loc = job.find('div', class_='location')
                location = ', '.join([li.get_text(strip=True) for li in loc.find_all('li')]) if loc else 'N/A'
                
                time_tag = job.find('div', class_='time')
                post_date = 'N/A'
                if time_tag:
                    for li in time_tag.find_all('li'):
                        if "Cập nhật" in li.get_text():
                            t = li.find('time')
                            post_date = t.get_text(strip=True) if t else 'N/A'
                            break
                
                welfare = job.find('ul', class_='welfare')
                tags = ', '.join([li.get_text(strip=True) for li in welfare.find_all('li')]) if welfare else 'N/A'
                
                jobs.append((
                    f"{SOURCE_NAME}_{job_id}", job_title, company, img_url, salary,
                    location, extract_city(location), "N/A", "N/A", post_date, tags,
                    classify_it_role(job_title, tags), "N/A", "N/A", job_link,
                    time.strftime('%Y-%m-%d %H:%M:%S'), "Careerviet"
                ))
            except: continue
        
        logger.info(f"Trang {page}: {len(jobs)} jobs")
        return page, jobs
    except Exception as e:
        logger.warning(f"Trang {page} lỗi: {e}")
        return page, []

def run_fast_crawl(start_page, end_page, workers=10):
    logger.info(f"=== FAST CRAWL: {start_page}-{end_page} với {workers} workers ===")
    start_time = time.time()
    
    all_jobs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(scrape_page, p): p for p in range(start_page, end_page + 1)}
        for future in concurrent.futures.as_completed(futures):
            _, jobs = future.result()
            all_jobs.extend(jobs)
    
    # Lưu DB
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS jobs (
        JobID TEXT PRIMARY KEY, Title TEXT, Company TEXT, CompanyImageURL TEXT,
        Salary TEXT, Location TEXT, City TEXT, Experience TEXT, Description TEXT,
        PostDate TEXT, Tags TEXT, ITRoleType TEXT, MainProgrammingLanguages TEXT,
        KeyTechnologies TEXT, Link TEXT, ScrapeDate TEXT, Source TEXT)''')
    
    cursor.executemany('INSERT OR IGNORE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', all_jobs)
    saved = cursor.rowcount
    conn.commit()
    conn.close()
    
    elapsed = time.time() - start_time
    logger.info(f"=== XONG: {len(all_jobs)} jobs, {saved} mới trong {elapsed:.1f}s ===")

if __name__ == "__main__":
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    end = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    run_fast_crawl(start, end, workers)
