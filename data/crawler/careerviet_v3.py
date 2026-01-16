# File: crawler/careerviet_v3.py
# Crawl Careerviet - Fixed version
import requests
from bs4 import BeautifulSoup
import sqlite3
import os
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import threading

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, 'db', 'careerviet', 'it_jobs_new.db')

# Lock for thread-safe database operations
db_lock = threading.Lock()

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
}

def get_session():
    session = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

SESSION = get_session()

def setup_database():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            JobID TEXT PRIMARY KEY,
            Title TEXT,
            Company TEXT,
            Salary TEXT,
            Location TEXT,
            Experience TEXT,
            PostDate TEXT,
            Skills TEXT,
            Description TEXT,
            Link TEXT,
            ScrapeDate TEXT,
            Source TEXT
        )
    ''')
    conn.commit()
    return conn, cursor

TECH_KEYWORDS = [
    'Python', 'Java', 'JavaScript', 'TypeScript', 'C#', 'C++', 'PHP', 'Ruby', 'Go', 'Golang',
    'Swift', 'Kotlin', 'Rust', 'Scala', 'Perl', 'Dart', 'SQL', 'HTML', 'CSS',
    'React', 'Angular', 'Vue', 'Node.js', 'NodeJS', 'Express', 'Django', 'Flask', 'FastAPI',
    'Spring', 'Spring Boot', '.NET', 'ASP.NET', 'Laravel', 'Rails', 'Next.js', 'Nuxt',
    'Flutter', 'React Native', 'iOS', 'Android',
    'Docker', 'Kubernetes', 'K8s', 'AWS', 'Azure', 'GCP', 'Jenkins', 'GitLab', 'CI/CD',
    'Terraform', 'Ansible', 'Linux', 'Nginx',
    'MongoDB', 'PostgreSQL', 'MySQL', 'Redis', 'Elasticsearch', 'Oracle', 'SQL Server',
    'Kafka', 'RabbitMQ', 'Git', 'Agile', 'Scrum', 'REST', 'API', 'GraphQL', 'Microservices',
    'Machine Learning', 'AI', 'Deep Learning', 'TensorFlow', 'PyTorch',
]

def extract_skills_from_text(text):
    if not text:
        return []
    found = []
    text_lower = text.lower()
    for tech in TECH_KEYWORDS:
        pattern = r'\b' + re.escape(tech.lower()) + r'\b'
        if re.search(pattern, text_lower):
            if tech not in found:
                found.append(tech)
    return found

def get_job_detail(job_url):
    """Lấy chi tiết job"""
    try:
        resp = SESSION.get(job_url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            return [], "", ""
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Lấy description
        description = ""
        for selector in ['div.job-description', 'div.content-tab', 'div.job-detail-content', 'div.detail-row']:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                description = desc_elem.get_text(separator=' ', strip=True)[:3000]
                break
        
        # Lấy experience
        experience = ""
        exp_elem = soup.find(string=re.compile(r'Kinh nghiệm|Experience', re.I))
        if exp_elem:
            parent = exp_elem.find_parent(['div', 'li', 'p', 'span'])
            if parent:
                experience = parent.get_text(strip=True)[:100]
        
        # Extract skills từ description
        skills = extract_skills_from_text(description)
        
        return skills, description, experience
        
    except Exception as e:
        return [], "", ""

def scrape_list_page(page_num, category='c1'):
    """Scrape danh sách jobs từ 1 trang
    category: c1 = Phần mềm, c63 = Phần cứng/Mạng
    """
    # URL mới của CareerViet
    if category == 'c1':
        base = 'cntt-phan-mem-c1'
    else:
        base = 'cntt-phan-cung-mang-c63'
    
    if page_num == 1:
        url = f"https://careerviet.vn/viec-lam/{base}-vi.html"
    else:
        url = f"https://careerviet.vn/viec-lam/{base}-trang-{page_num}-vi.html"
    
    try:
        resp = SESSION.get(url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            return []
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        jobs = []
        seen_ids = set()
        
        # Tìm các job cards
        job_cards = soup.find_all('div', class_='job-item')
        
        for card in job_cards:
            try:
                # Tìm title link - link đầu tiên có class job_link hoặc title
                title_link = card.find('a', class_='job_link') or card.find('a', class_='title')
                if not title_link:
                    # Tìm link trong h2/h3
                    heading = card.find(['h2', 'h3'])
                    if heading:
                        title_link = heading.find('a')
                
                if not title_link:
                    continue
                
                link = title_link.get('href', '')
                if not link or '/tim-viec-lam/' not in link:
                    continue
                
                if not link.startswith('http'):
                    link = 'https://careerviet.vn' + link
                
                # Extract JobID
                job_id_match = re.search(r'\.([A-Z0-9]+)\.html', link)
                if not job_id_match:
                    continue
                
                job_id = f"careerviet_{job_id_match.group(1)}"
                
                # Skip duplicates
                if job_id in seen_ids:
                    continue
                seen_ids.add(job_id)
                
                # Title
                title = title_link.get_text(strip=True)
                if not title or len(title) < 5:
                    continue
                
                # Company
                company = ""
                company_elem = card.find('a', class_='company-name') or card.find('p', class_='company-name')
                if company_elem:
                    company = company_elem.get_text(strip=True)
                
                # Salary
                salary = "Thỏa thuận"
                salary_elem = card.find('div', class_='salary') or card.find('span', class_='salary')
                if salary_elem:
                    salary = salary_elem.get_text(strip=True)
                
                # Location
                location = ""
                loc_elem = card.find('div', class_='location') or card.find('span', class_='location')
                if loc_elem:
                    location = loc_elem.get_text(strip=True)
                
                # Date
                date = ""
                date_elem = card.find('div', class_='time') or card.find('span', class_='time')
                if date_elem:
                    date = date_elem.get_text(strip=True)
                
                jobs.append({
                    'JobID': job_id,
                    'Title': title,
                    'Company': company,
                    'Salary': salary,
                    'Location': location,
                    'PostDate': date,
                    'Link': link
                })
                
            except Exception as e:
                continue
        
        return jobs
        
    except Exception as e:
        print(f"Error scraping page {page_num}: {e}")
        return []

def process_job(job):
    """Process 1 job"""
    skills, description, experience = get_job_detail(job['Link'])
    
    # Extract từ title
    title_skills = extract_skills_from_text(job['Title'])
    for s in title_skills:
        if s not in skills:
            skills.append(s)
    
    job['Skills'] = ', '.join(skills) if skills else ""
    job['Description'] = description[:2000] if description else ""
    job['Experience'] = experience if experience else ""
    job['ScrapeDate'] = time.strftime('%Y-%m-%d %H:%M:%S')
    job['Source'] = 'CareerViet'
    
    return job

def main():
    print("="*60)
    print("CAREERVIET CRAWLER V3")
    print("="*60)
    
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
            print(f"Đã xóa DB cũ")
        except:
            print("Không thể xóa DB cũ, sẽ ghi đè")
    
    conn, cursor = setup_database()
    all_jobs = []
    
    print("\n[1/3] Scraping job listings...")
    
    categories = [
        ('c1', 'CNTT - Phần mềm', 60),      # ~970 jobs
        ('c63', 'CNTT - Phần cứng/Mạng', 30) # ~464 jobs
    ]
    
    for cat_id, cat_name, max_pages in categories:
        print(f"\n  === {cat_name} ===")
        empty_pages = 0
        for page in range(1, max_pages + 1):
            jobs = scrape_list_page(page, cat_id)
            if not jobs:
                empty_pages += 1
                if empty_pages >= 3:
                    print(f"    3 empty pages, stopping {cat_name}.")
                    break
                continue
            
            empty_pages = 0
            all_jobs.extend(jobs)
            print(f"    Page {page}: {len(jobs)} jobs (total: {len(all_jobs)})")
            time.sleep(1)
    
    print(f"\nTổng: {len(all_jobs)} jobs")
    
    print("\n[2/3] Getting job details...")
    processed = []
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(process_job, job): job for job in all_jobs}
        
        for i, future in enumerate(as_completed(futures)):
            try:
                job = future.result()
                processed.append(job)
                if (len(processed)) % 100 == 0:
                    print(f"  Processed {len(processed)}/{len(all_jobs)}...")
            except Exception as e:
                print(f"  Error processing job: {e}")
    
    print(f"\n[3/3] Saving {len(processed)} jobs to database...")
    saved = 0
    for job in processed:
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                job['JobID'], job['Title'], job['Company'], job['Salary'],
                job['Location'], job['Experience'], job['PostDate'], job['Skills'],
                job['Description'], job['Link'], job['ScrapeDate'], job['Source']
            ))
            saved += 1
            if saved % 200 == 0:
                conn.commit()
                print(f"  Saved {saved}...")
        except Exception as e:
            print(f"  Error saving: {e}")
    
    conn.commit()
    print(f"  Total saved: {saved}")
    
    print(f"\n{'='*60}")
    print(f"HOÀN THÀNH!")
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    total = cursor.fetchone()[0]
    print(f"Total in DB: {total} jobs")
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE Skills != '' AND Skills IS NOT NULL")
    with_skills = cursor.fetchone()[0]
    print(f"With skills: {with_skills}")
    print("="*60)
    
    conn.close()

if __name__ == "__main__":
    main()
