# File: tools/normalize_v2.py
# Chuẩn hóa và merge databases với logic extract skills tốt hơn
# + Filter VLance chỉ giữ jobs IT thực sự
import sqlite3
import os
import re
import json
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DB = os.path.join(PROJECT_ROOT, 'db', 'all_jobs_normalized.db')

# === PROGRAMMING LANGUAGES ===
# Chỉ match whole word, tránh match sai như "R" trong "Sre"
PROGRAMMING_LANGUAGES = {
    'Python': [r'\bpython\b'],
    'Java': [r'\bjava\b(?!script)'],  # Java nhưng không phải JavaScript
    'JavaScript': [r'\bjavascript\b', r'\bjs\b'],
    'TypeScript': [r'\btypescript\b', r'\bts\b'],
    'C#': [r'\bc#\b', r'\bcsharp\b'],
    'C++': [r'\bc\+\+\b', r'\bcpp\b'],
    'C': [r'\bc\b(?!\+|\#|ss)'],  # C nhưng không phải C++, C#, CSS
    'PHP': [r'\bphp\b'],
    'Ruby': [r'\bruby\b'],
    'Go': [r'\bgolang\b', r'\bgo\s+lang\b', r'\bgo\b(?=\s+developer|\s+engineer|\s+programming)'],
    'Golang': [r'\bgolang\b'],
    'Swift': [r'\bswift\b'],
    'Kotlin': [r'\bkotlin\b'],
    'Rust': [r'\brust\b'],
    'Scala': [r'\bscala\b'],
    'R': [r'\br\s+programming\b', r'\br\s+language\b', r'\br\b(?=\s+studio)'],  # Chỉ match R programming
    'Perl': [r'\bperl\b'],
    'Dart': [r'\bdart\b'],
    'SQL': [r'\bsql\b'],
    'HTML': [r'\bhtml\b', r'\bhtml5\b'],
    'CSS': [r'\bcss\b', r'\bcss3\b', r'\bscss\b', r'\bsass\b'],
    'Shell': [r'\bshell\b', r'\bbash\b'],
    'Objective-C': [r'\bobjective-c\b', r'\bobjc\b'],
}

# === TECHNOLOGIES/FRAMEWORKS ===
TECHNOLOGIES = [
    'React', 'React.js', 'ReactJS', 'Vue', 'Vue.js', 'VueJS', 'Angular', 'AngularJS',
    'Node.js', 'NodeJS', 'Express', 'Express.js', 'Next.js', 'NextJS', 'Nuxt', 'Nuxt.js',
    'Django', 'Flask', 'FastAPI', 'Spring', 'Spring Boot', 'SpringBoot',
    '.NET', 'ASP.NET', 'Entity Framework', 'Laravel', 'Symfony', 'CodeIgniter',
    'Rails', 'Ruby on Rails', 'Sinatra',
    'Flutter', 'React Native', 'Xamarin', 'Ionic',
    'Docker', 'Kubernetes', 'K8s', 'AWS', 'Amazon Web Services', 'Azure', 'GCP', 'Google Cloud',
    'Jenkins', 'GitLab CI', 'GitHub Actions', 'CircleCI', 'Travis CI',
    'Terraform', 'Ansible', 'Puppet', 'Chef',
    'MongoDB', 'PostgreSQL', 'MySQL', 'MariaDB', 'Redis', 'Elasticsearch', 'Cassandra',
    'Oracle', 'SQL Server', 'MSSQL', 'SQLite', 'DynamoDB',
    'Kafka', 'RabbitMQ', 'ActiveMQ', 'Redis Queue',
    'Linux', 'Ubuntu', 'CentOS', 'Nginx', 'Apache',
    'GraphQL', 'REST API', 'RESTful', 'gRPC', 'WebSocket',
    'Microservices', 'Serverless', 'Lambda',
    'TensorFlow', 'PyTorch', 'Keras', 'Scikit-learn', 'Pandas', 'NumPy',
    'Spark', 'Hadoop', 'Airflow', 'Databricks',
    'Git', 'SVN', 'Mercurial',
    'Jira', 'Confluence', 'Trello',
    'Figma', 'Sketch', 'Adobe XD', 'Photoshop', 'Illustrator',
    'Unity', 'Unreal Engine', 'Cocos2d',
    'SAP', 'Salesforce', 'ServiceNow', 'Odoo',
]

# === IT ROLE KEYWORDS ===
ROLE_KEYWORDS = {
    "Backend Developer": ["backend", "back-end", "back end", "server-side", "api developer"],
    "Frontend Developer": ["frontend", "front-end", "front end", "ui developer", "web developer"],
    "Fullstack Developer": ["fullstack", "full-stack", "full stack"],
    "Mobile Developer": ["mobile", "ios developer", "android developer", "flutter", "react native", "mobile app"],
    "DevOps Engineer": ["devops", "sre", "site reliability", "platform engineer", "infrastructure engineer"],
    "Data Engineer": ["data engineer", "etl", "data pipeline", "big data engineer"],
    "Data Scientist": ["data scientist", "machine learning", "ml engineer", "ai engineer", "deep learning"],
    "Data Analyst": ["data analyst", "business analyst", "bi analyst", "phân tích dữ liệu", "business intelligence"],
    "QA/Tester": ["qa", "tester", "quality assurance", "test engineer", "automation test", "kiểm thử", "testing"],
    "Security Engineer": ["security", "cybersecurity", "penetration", "infosec", "bảo mật", "soc analyst"],
    "Cloud Engineer": ["cloud engineer", "aws engineer", "azure engineer", "gcp engineer", "cloud architect"],
    "Database Administrator": ["dba", "database admin", "quản trị csdl", "database administrator"],
    "Network Engineer": ["network engineer", "network admin", "mạng", "cisco", "ccna", "ccnp"],
    "System Administrator": ["sysadmin", "system admin", "linux admin", "quản trị hệ thống", "system engineer"],
    "Project Manager": ["project manager", "scrum master", "quản lý dự án", "delivery manager"],
    "Product Manager": ["product manager", "product owner", "po"],
    "UI/UX Designer": ["ui/ux", "ux designer", "ui designer", "product designer", "thiết kế giao diện"],
    "Technical Lead": ["tech lead", "technical lead", "team lead", "engineering manager", "trưởng nhóm"],
    "Solution Architect": ["solution architect", "software architect", "enterprise architect", "kiến trúc sư"],
    "ERP/SAP": ["sap", "erp", "oracle erp", "sap consultant", "sap developer"],
    "IT Support": ["it support", "helpdesk", "technical support", "hỗ trợ it", "it helpdesk"],
    "Software Engineer": ["software engineer", "developer", "programmer", "lập trình viên", "kỹ sư phần mềm", "coder"],
}

# === VLANCE IT KEYWORDS - để filter jobs IT thực sự ===
VLANCE_IT_KEYWORDS = [
    # Programming
    'python', 'java', 'javascript', 'php', 'c#', 'c++', 'ruby', 'golang', 'swift', 'kotlin',
    'typescript', 'nodejs', 'react', 'angular', 'vue', 'flutter', 'django', 'laravel', 'spring',
    # Roles
    'developer', 'lập trình', 'programmer', 'coder', 'software', 'phần mềm', 'backend', 'frontend',
    'fullstack', 'mobile app', 'web app', 'devops', 'data engineer', 'data scientist',
    # Technologies
    'api', 'database', 'mysql', 'postgresql', 'mongodb', 'aws', 'docker', 'kubernetes',
    'machine learning', 'ai', 'deep learning', 'automation', 'bot', 'scraping', 'crawler',
    # Design (IT related)
    'ui/ux', 'figma', 'website', 'landing page', 'wordpress developer',
]

# === VLANCE NON-IT KEYWORDS - để loại bỏ ===
VLANCE_NON_IT_KEYWORDS = [
    'review', 'đánh giá', 'seeding', 'content', 'viết bài', 'copywriter', 'seo content',
    'marketing', 'quảng cáo', 'facebook ads', 'google ads', 'tiktok',
    'dịch thuật', 'biên dịch', 'phiên dịch', 'translate',
    'nhập liệu', 'data entry', 'gõ văn bản',
    'telesale', 'bán hàng', 'kinh doanh',
    'video edit', 'chỉnh sửa video', 'youtube', 'tiktok edit',
    'logo', 'banner', 'poster', 'brochure', 'catalogue', 'name card',
    'voice over', 'thu âm', 'lồng tiếng',
    'ảnh sản phẩm', 'chụp ảnh', 'retouch',
]

def normalize_city(location):
    """Chuẩn hóa tên thành phố"""
    if not location:
        return "Khác"
    
    loc_lower = location.lower()
    
    city_mapping = {
        "Hà Nội": ["hà nội", "ha noi", "hanoi", "hn"],
        "Hồ Chí Minh": ["hồ chí minh", "ho chi minh", "hcm", "tphcm", "sài gòn", "saigon", "tp.hcm", "tp hcm"],
        "Đà Nẵng": ["đà nẵng", "da nang", "danang"],
        "Cần Thơ": ["cần thơ", "can tho"],
        "Hải Phòng": ["hải phòng", "hai phong"],
        "Bình Dương": ["bình dương", "binh duong"],
        "Đồng Nai": ["đồng nai", "dong nai"],
        "Bắc Ninh": ["bắc ninh", "bac ninh"],
        "Hưng Yên": ["hưng yên", "hung yen"],
        "Toàn Quốc": ["toàn quốc", "all", "remote", "việt nam", "viet nam", "anywhere"],
    }
    
    for city, variants in city_mapping.items():
        if any(v in loc_lower for v in variants):
            return city
    
    return "Khác"

def extract_languages(text):
    """Extract programming languages từ text với regex chính xác"""
    if not text:
        return []
    
    found = []
    text_lower = text.lower()
    
    for lang, patterns in PROGRAMMING_LANGUAGES.items():
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                if lang not in found:
                    found.append(lang)
                break
    
    return found

def extract_technologies(text):
    """Extract technologies/frameworks từ text"""
    if not text:
        return []
    
    found = []
    text_lower = text.lower()
    
    for tech in TECHNOLOGIES:
        # Escape special chars và match whole word
        pattern = r'\b' + re.escape(tech.lower()).replace(r'\.', r'\.?') + r'\b'
        if re.search(pattern, text_lower):
            if tech not in found:
                found.append(tech)
    
    return found

def classify_role(title, tags="", description=""):
    """Phân loại IT role"""
    combined = f"{title} {tags} {description}".lower()
    
    for role, keywords in ROLE_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            return role
    
    return "Other IT"

def parse_salary(salary_text):
    """Parse salary thành min/max (triệu VND)"""
    if not salary_text or salary_text in ["N/A", "Thỏa thuận", "Cạnh tranh", "Thương lượng"]:
        return None, None
    
    text = salary_text.lower().replace(",", "").replace(".", "")
    
    # USD
    usd_match = re.search(r'(\d+)\s*(?:-|~|đến|to)?\s*(\d+)?\s*(?:usd|\$)', text)
    if usd_match:
        min_usd = int(usd_match.group(1))
        max_usd = int(usd_match.group(2)) if usd_match.group(2) else min_usd
        return round(min_usd * 25 / 1000, 1), round(max_usd * 25 / 1000, 1)
    
    # Triệu VND
    vnd_match = re.search(r'(\d+)\s*(?:-|~|đến)?\s*(\d+)?\s*(?:tr|triệu)', text)
    if vnd_match:
        min_vnd = int(vnd_match.group(1))
        max_vnd = int(vnd_match.group(2)) if vnd_match.group(2) else min_vnd
        return float(min_vnd), float(max_vnd)
    
    return None, None

def is_vlance_it_job(title, skills, description):
    """Kiểm tra xem job VLance có phải IT thực sự không"""
    combined = f"{title} {skills} {description}".lower()
    
    # Loại bỏ nếu có non-IT keywords
    for kw in VLANCE_NON_IT_KEYWORDS:
        if kw in combined:
            return False
    
    # Chấp nhận nếu có IT keywords
    for kw in VLANCE_IT_KEYWORDS:
        if kw in combined:
            return True
    
    return False


def create_output_db():
    """Tạo database output"""
    conn = sqlite3.connect(OUTPUT_DB)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            JobID TEXT PRIMARY KEY,
            Title TEXT,
            Company TEXT,
            Location TEXT,
            City TEXT,
            SalaryText TEXT,
            SalaryMin REAL,
            SalaryMax REAL,
            ITRoleType TEXT,
            ProgrammingLanguages TEXT,
            Technologies TEXT,
            Skills TEXT,
            Description TEXT,
            PostDate TEXT,
            ScrapeDate TEXT,
            Source TEXT
        )
    ''')
    conn.commit()
    return conn, cursor

def import_vietnamworks(output_cursor):
    """Import từ Vietnamworks"""
    db_path = os.path.join(PROJECT_ROOT, 'db', 'vietnamworks', 'it_jobs.db')
    if not os.path.exists(db_path):
        print(f"  [SKIP] {db_path} không tồn tại")
        return 0
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs")
    rows = cursor.fetchall()
    cols = [desc[0] for desc in cursor.description]
    
    count = 0
    for row in rows:
        data = dict(zip(cols, row))
        
        title = data.get("Title", "")
        tags = data.get("Tags", "")
        location = data.get("Location", "")
        salary_text = data.get("Salary", "")
        
        # Extract từ title + tags
        combined_text = f"{title} {tags}"
        languages = extract_languages(combined_text)
        technologies = extract_technologies(combined_text)
        
        city = normalize_city(location)
        role = classify_role(title, tags)
        salary_min, salary_max = parse_salary(salary_text)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                ", ".join(languages) if languages else "",
                ", ".join(technologies) if technologies else "",
                tags,
                data.get("Description", ""),
                data.get("PostDate", ""),
                data.get("ScrapeDate", ""),
                "Vietnamworks"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

def import_careerviet(output_cursor):
    """Import từ Careerviet"""
    db_path = os.path.join(PROJECT_ROOT, 'db', 'careerviet', 'it_jobs.db')
    if not os.path.exists(db_path):
        print(f"  [SKIP] {db_path} không tồn tại")
        return 0
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs")
    rows = cursor.fetchall()
    cols = [desc[0] for desc in cursor.description]
    
    count = 0
    for row in rows:
        data = dict(zip(cols, row))
        
        title = data.get("Title", "")
        skills = data.get("Skills", "") or data.get("Tags", "")
        description = data.get("Description", "")
        location = data.get("Location", "")
        salary_text = data.get("Salary", "")
        
        # Extract từ title + skills + description
        combined_text = f"{title} {skills} {description}"
        languages = extract_languages(combined_text)
        technologies = extract_technologies(combined_text)
        
        city = normalize_city(location)
        role = classify_role(title, skills, description)
        salary_min, salary_max = parse_salary(salary_text)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                ", ".join(languages) if languages else "",
                ", ".join(technologies) if technologies else "",
                skills,
                description[:2000] if description else "",
                data.get("PostDate", ""),
                data.get("ScrapeDate", ""),
                "Careerviet"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

def import_topcv(output_cursor):
    """Import từ TopCV"""
    db_path = os.path.join(PROJECT_ROOT, 'db', 'topcv', 'it_jobs.db')
    if not os.path.exists(db_path):
        print(f"  [SKIP] {db_path} không tồn tại")
        return 0
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs")
    rows = cursor.fetchall()
    cols = [desc[0] for desc in cursor.description]
    
    count = 0
    for row in rows:
        data = dict(zip(cols, row))
        
        title = data.get("Title", "")
        tags = data.get("Tags", "")
        location = data.get("Location", "")
        salary_text = data.get("Salary", "")
        
        # Extract từ title + tags
        combined_text = f"{title} {tags}"
        languages = extract_languages(combined_text)
        technologies = extract_technologies(combined_text)
        
        city = normalize_city(location)
        role = classify_role(title, tags)
        salary_min, salary_max = parse_salary(salary_text)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                ", ".join(languages) if languages else "",
                ", ".join(technologies) if technologies else "",
                tags,
                "",
                data.get("PostDate", ""),
                data.get("ScrapeDate", ""),
                "TopCV"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

def import_vlance(output_cursor):
    """Import từ VLance - CHỈ LẤY JOBS IT THỰC SỰ"""
    db_path = os.path.join(PROJECT_ROOT, 'db', 'vlance', 'it_jobs.db')
    if not os.path.exists(db_path):
        print(f"  [SKIP] {db_path} không tồn tại")
        return 0
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs")
    rows = cursor.fetchall()
    cols = [desc[0] for desc in cursor.description]
    
    count = 0
    filtered_count = 0
    
    for row in rows:
        data = dict(zip(cols, row))
        
        title = data.get("Title", "")
        skills_raw = data.get("Skills", "")
        description = data.get("JobDescription", "")
        location = data.get("Location", "")
        budget = data.get("BudgetText", "")
        
        # Parse skills từ JSON
        skills = ""
        if skills_raw and skills_raw != "[]":
            try:
                skills_list = json.loads(skills_raw) if skills_raw.startswith('[') else skills_raw.split(',')
                skills = ", ".join([s.strip() for s in skills_list if s.strip()])
            except:
                skills = skills_raw
        
        # FILTER: Chỉ lấy jobs IT thực sự
        if not is_vlance_it_job(title, skills, description or ""):
            filtered_count += 1
            continue
        
        # Extract languages và technologies
        combined_text = f"{title} {skills} {description}"
        languages = extract_languages(combined_text)
        technologies = extract_technologies(combined_text)
        
        city = normalize_city(location)
        role = classify_role(title, skills, description or "")
        salary_min, salary_max = parse_salary(budget)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                "",  # No company for freelance
                location,
                city,
                budget,
                salary_min,
                salary_max,
                role,
                ", ".join(languages) if languages else "",
                ", ".join(technologies) if technologies else "",
                skills,
                description[:2000] if description else "",
                data.get("ScrapeDate", "").split()[0] if data.get("ScrapeDate") else "",
                data.get("ScrapeDate", ""),
                "VLance"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    print(f"  -> Filtered out {filtered_count} non-IT jobs")
    return count


def main():
    print("="*60)
    print("NORMALIZE & MERGE V2 - Better Skills Extraction")
    print("="*60)
    
    # Xóa DB cũ
    if os.path.exists(OUTPUT_DB):
        os.remove(OUTPUT_DB)
        print(f"Đã xóa DB cũ: {OUTPUT_DB}")
    
    conn, cursor = create_output_db()
    total = 0
    
    # Import từng nguồn
    print("\n[1/4] Importing Vietnamworks...")
    count = import_vietnamworks(cursor)
    print(f"  -> {count} jobs")
    total += count
    conn.commit()
    
    print("\n[2/4] Importing Careerviet...")
    count = import_careerviet(cursor)
    print(f"  -> {count} jobs")
    total += count
    conn.commit()
    
    print("\n[3/4] Importing TopCV...")
    count = import_topcv(cursor)
    print(f"  -> {count} jobs")
    total += count
    conn.commit()
    
    print("\n[4/4] Importing VLance (filtered)...")
    count = import_vlance(cursor)
    print(f"  -> {count} IT jobs")
    total += count
    conn.commit()
    
    # Thống kê
    print("\n" + "="*60)
    print("THỐNG KÊ SAU KHI CHUẨN HÓA")
    print("="*60)
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    print(f"Tổng số jobs: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT Source, COUNT(*) FROM jobs GROUP BY Source ORDER BY COUNT(*) DESC")
    print("\nTheo nguồn:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT City, COUNT(*) FROM jobs GROUP BY City ORDER BY COUNT(*) DESC LIMIT 10")
    print("\nTop 10 thành phố:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT ITRoleType, COUNT(*) FROM jobs GROUP BY ITRoleType ORDER BY COUNT(*) DESC LIMIT 15")
    print("\nTop 15 IT Role:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE ProgrammingLanguages != '' AND ProgrammingLanguages IS NOT NULL")
    print(f"\nJobs có Programming Languages: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE Technologies != '' AND Technologies IS NOT NULL")
    print(f"Jobs có Technologies: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE SalaryMin IS NOT NULL")
    print(f"Jobs có Salary data: {cursor.fetchone()[0]}")
    
    # Top languages
    cursor.execute("SELECT ProgrammingLanguages FROM jobs WHERE ProgrammingLanguages != ''")
    lang_counts = {}
    for row in cursor.fetchall():
        for lang in row[0].split(', '):
            lang = lang.strip()
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
    
    print("\nTop 15 Programming Languages:")
    for lang, cnt in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:15]:
        print(f"  {lang}: {cnt}")
    
    conn.close()
    print(f"\n✓ Đã lưu vào: {OUTPUT_DB}")

if __name__ == "__main__":
    main()
