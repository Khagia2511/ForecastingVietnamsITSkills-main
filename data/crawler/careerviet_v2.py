# File: crawler/careerviet_v2.py
# Crawl Careerviet với skills từ job detail page
import requests
from bs4 import BeautifulSoup
import sqlite3
import os
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, 'db', 'careerviet', 'it_jobs.db')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
}

# Session với retry
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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
    conn = sqlite3.connect(DB_PATH)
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

def get_job_detail(job_url):
    """Lấy chi tiết job từ trang detail"""
    try:
        resp = SESSION.get(job_url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            return None, None, None
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Lấy skills từ các tag
        skills = []
        
        # Tìm trong phần "Kỹ năng" hoặc "Skills"
        skill_section = soup.find('div', class_='skills-tag') or soup.find('div', class_='job-tags')
        if skill_section:
            for tag in skill_section.find_all(['span', 'a', 'li']):
                text = tag.get_text(strip=True)
                if text and len(text) < 50:
                    skills.append(text)
        
        # Tìm trong các label/tag khác
        for tag_container in soup.find_all(['div', 'ul'], class_=lambda c: c and ('tag' in str(c).lower() or 'skill' in str(c).lower())):
            for item in tag_container.find_all(['span', 'a', 'li']):
                text = item.get_text(strip=True)
                if text and len(text) < 50 and text not in skills:
                    skills.append(text)
        
        # Lấy description
        description = ""
        desc_section = soup.find('div', class_='job-description') or soup.find('div', class_='content-tab')
        if desc_section:
            description = desc_section.get_text(separator=' ', strip=True)[:3000]
        
        # Lấy experience
        experience = "N/A"
        exp_section = soup.find(string=re.compile(r'Kinh nghiệm|Experience', re.I))
        if exp_section:
            parent = exp_section.find_parent(['div', 'li', 'p'])
            if parent:
                experience = parent.get_text(strip=True)[:100]
        
        return skills, description, experience
        
    except Exception as e:
        print(f"  Error getting detail: {e}")
        return None, None, None

def extract_skills_from_text(text):
    """Extract programming languages và technologies từ text"""
    if not text:
        return []
    
    # Danh sách skills cần tìm
    tech_keywords = [
        # Languages
        'Python', 'Java', 'JavaScript', 'TypeScript', 'C#', 'C++', 'PHP', 'Ruby', 'Go', 'Golang',
        'Swift', 'Kotlin', 'Rust', 'Scala', 'Perl', 'R', 'Dart', 'SQL', 'HTML', 'CSS',
        # Frameworks
        'React', 'Angular', 'Vue', 'Node.js', 'NodeJS', 'Express', 'Django', 'Flask', 'FastAPI',
        'Spring', 'Spring Boot', '.NET', 'ASP.NET', 'Laravel', 'Rails', 'Next.js', 'Nuxt',
        # Mobile
        'Flutter', 'React Native', 'iOS', 'Android', 'Swift', 'Kotlin',
        # DevOps
        'Docker', 'Kubernetes', 'K8s', 'AWS', 'Azure', 'GCP', 'Jenkins', 'GitLab', 'CI/CD',
        'Terraform', 'Ansible', 'Linux', 'Nginx',
        # Database
        'MongoDB', 'PostgreSQL', 'MySQL', 'Redis', 'Elasticsearch', 'Oracle', 'SQL Server',
        # Other
        'Git', 'Agile', 'Scrum', 'REST', 'API', 'GraphQL', 'Microservices', 'Machine Learning',
        'AI', 'Deep Learning', 'TensorFlow', 'PyTorch', 'Kafka', 'RabbitMQ'
    ]
    
    found = []
    text_lower = text.lower()
    
    for tech in tech_keywords:
        # Match whole word
        pattern = r'\b' + re.escape(tech.lower()) + r'\b'
        if re.search(pattern, text_lower):
            if tech not in found:
                found.append(tech)
    
    return found

def scrape_list_page(page_num):
    """Scrape danh sách jobs từ 1 trang"""
    url = f"https://careerviet.vn/vi/tim-viec-lam/it-phan-mem-c1-trang-{page_num}-vi.html"
    
    try:
        resp = SESSION.get(url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            return []
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        jobs = []
        
        # Tìm các job cards
        job_cards = soup.find_all('div', class_='job-item')
        if not job_cards:
            job_cards = soup.find_all('article', class_='job-item')
        if not job_cards:
            job_cards = soup.find_all('div', class_='job')
        
        for card in job_cards:
            try:
                # Title và Link
                title_elem = card.find('a', class_='job-title') or card.find('h2', class_='title')
                if not title_elem:
                    title_elem = card.find('a', href=lambda h: h and '/tim-viec-lam/' in h)
                
                if not title_elem:
                    continue
                
                if title_elem.name == 'a':
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '')
                else:
                    title = title_elem.get_text(strip=True)
                    link_elem = title_elem.find('a') or card.find('a', href=lambda h: h and '/tim-viec-lam/' in h)
                    link = link_elem.get('href', '') if link_elem else ''
                
                if not link:
                    continue
                if not link.startswith('http'):
                    link = 'https://careerviet.vn' + link
                
                # Job ID
                job_id_match = re.search(r'\.([A-Z0-9]+)\.html', link)
                job_id = f"careerviet_{job_id_match.group(1)}" if job_id_match else f"careerviet_{hash(link)}"
                
                # Company
                company_elem = card.find('a', class_='company-name') or card.find('span', class_='company')
                company = company_elem.get_text(strip=True) if company_elem else "N/A"
                
                # Salary
                salary_elem = card.find('span', class_='salary') or card.find('div', class_='salary')
                salary = salary_elem.get_text(strip=True) if salary_elem else "Thỏa thuận"
                
                # Location
                location_elem = card.find('span', class_='location') or card.find('div', class_='location')
                location = location_elem.get_text(strip=True) if location_elem else "N/A"
                
                # Post date
                date_elem = card.find('span', class_='time') or card.find('div', class_='date')
                post_date = date_elem.get_text(strip=True) if date_elem else "N/A"
                
                jobs.append({
                    'JobID': job_id,
                    'Title': title,
                    'Company': company,
                    'Salary': salary,
                    'Location': location,
                    'PostDate': post_date,
                    'Link': link
                })
                
            except Exception as e:
                continue
        
        return jobs
        
    except Exception as e:
        print(f"Error scraping page {page_num}: {e}")
        return []

def process_job(job):
    """Process 1 job: lấy detail và extract skills"""
    skills_from_page, description, experience = get_job_detail(job['Link'])
    
    # Combine skills từ page và extract từ title/description
    all_skills = []
    if skills_from_page:
        all_skills.extend(skills_from_page)
    
    # Extract từ title
    title_skills = extract_skills_from_text(job['Title'])
    for s in title_skills:
        if s not in all_skills:
            all_skills.append(s)
    
    # Extract từ description
    if description:
        desc_skills = extract_skills_from_text(description)
        for s in desc_skills:
            if s not in all_skills:
                all_skills.append(s)
    
    job['Skills'] = ', '.join(all_skills) if all_skills else "N/A"
    job['Description'] = description[:2000] if description else "N/A"
    job['Experience'] = experience if experience else "N/A"
    job['ScrapeDate'] = time.strftime('%Y-%m-%d %H:%M:%S')
    job['Source'] = 'CareerViet'
    
    return job

def main():
    print("="*60)
    print("CAREERVIET CRAWLER V2 - With Skills Extraction")
    print("="*60)
    
    # Setup DB mới
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Đã xóa DB cũ: {DB_PATH}")
    
    conn, cursor = setup_database()
    
    total_jobs = 0
    all_jobs = []
    
    # Scrape list pages
    print("\n[1/2] Scraping job listings...")
    for page in range(1, 100):  # Max 100 pages
        jobs = scrape_list_page(page)
        if not jobs:
            print(f"  Page {page}: No jobs found, stopping.")
            break
        
        all_jobs.extend(jobs)
        print(f"  Page {page}: {len(jobs)} jobs")
        time.sleep(0.5)
    
    print(f"\nTổng cộng: {len(all_jobs)} jobs từ listings")
    
    # Process jobs với detail (parallel)
    print("\n[2/2] Getting job details and extracting skills...")
    processed_jobs = []
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(process_job, job): job for job in all_jobs}
        
        for i, future in enumerate(as_completed(futures)):
            try:
                job = future.result()
                processed_jobs.append(job)
                
                if (i + 1) % 50 == 0:
                    print(f"  Processed {i + 1}/{len(all_jobs)} jobs...")
                    
            except Exception as e:
                print(f"  Error: {e}")
    
    # Save to DB
    print("\n[3/3] Saving to database...")
    for job in processed_jobs:
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                job['JobID'],
                job['Title'],
                job['Company'],
                job['Salary'],
                job['Location'],
                job['Experience'],
                job['PostDate'],
                job['Skills'],
                job['Description'],
                job['Link'],
                job['ScrapeDate'],
                job['Source']
            ))
        except Exception as e:
            print(f"  DB Error: {e}")
    
    conn.commit()
    
    # Stats
    cursor.execute("SELECT COUNT(*) FROM jobs")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE Skills != 'N/A' AND Skills != ''")
    with_skills = cursor.fetchone()[0]
    
    print(f"\n{'='*60}")
    print(f"HOÀN THÀNH!")
    print(f"{'='*60}")
    print(f"Tổng jobs: {total}")
    if total > 0:
        print(f"Jobs có skills: {with_skills} ({with_skills*100/total:.1f}%)")
    
    conn.close()

if __name__ == "__main__":
    main()
