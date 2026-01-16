# File: tools/normalize_and_merge.py
# Chuẩn hóa và merge tất cả DB thành 1 DB thống nhất cho ML/Prediction
import sqlite3
import os
import re
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DB = os.path.join(PROJECT_ROOT, 'db', 'all_jobs_normalized.db')

# === CHUẨN HÓA THÀNH PHỐ ===
CITY_MAPPING = {
    "Hà Nội": ["hà nội", "ha noi", "hanoi", "hn"],
    "Hồ Chí Minh": ["hồ chí minh", "ho chi minh", "hcm", "tphcm", "sài gòn", "saigon", "tp.hcm"],
    "Đà Nẵng": ["đà nẵng", "da nang", "danang"],
    "Cần Thơ": ["cần thơ", "can tho"],
    "Hải Phòng": ["hải phòng", "hai phong"],
    "Bình Dương": ["bình dương", "binh duong"],
    "Đồng Nai": ["đồng nai", "dong nai"],
    "Bắc Ninh": ["bắc ninh", "bac ninh"],
    "Hưng Yên": ["hưng yên", "hung yen"],
    "Toàn Quốc": ["toàn quốc", "all", "remote", "việt nam"]
}

def normalize_city(location):
    if not location: return "Khác"
    loc_lower = location.lower()
    for city, variants in CITY_MAPPING.items():
        if any(v in loc_lower for v in variants):
            return city
    return "Khác"

# === CHUẨN HÓA IT ROLE ===
# Thứ tự quan trọng: specific roles trước, generic roles sau
ROLE_KEYWORDS = {
    # Specific roles first (ưu tiên cao)
    "DevOps Engineer": ["devops", "dev ops", "sre", "site reliability", "platform engineer", "infrastructure engineer", "cicd", "ci/cd"],
    "Cloud Engineer": ["cloud engineer", "aws engineer", "azure engineer", "gcp engineer", "cloud architect", "cloud specialist", "cloud adoption"],
    "Data Engineer": ["data engineer", "etl developer", "data pipeline", "big data engineer", "hadoop", "spark engineer", "airflow", "kỹ sư dữ liệu", "kỹ sư data"],
    "Data Scientist": ["data scientist", "data science", "machine learning", "ml engineer", "ai engineer", "deep learning", "nlp engineer", "computer vision", "ai expert", "ai consultant", "trí tuệ nhân tạo", "ai agent"],
    "Data Analyst": ["data analyst", "data analytics", "business analyst", "bi analyst", "bi developer", "phân tích dữ liệu", "business intelligence", "power bi", "tableau", "analytics manager", "analytics principle", "business analytics", "tổng hợp dữ liệu"],
    "Security Engineer": ["security engineer", "cybersecurity", "penetration tester", "infosec", "bảo mật", "security analyst", "soc analyst", "an toàn thông tin"],
    "Database Administrator": ["dba", "database admin", "database administrator", "quản trị csdl", "oracle dba", "sql server dba"],
    "Network Engineer": ["network engineer", "network admin", "mạng", "cisco", "firewall", "ccna", "ccnp", "viễn thông", "telecommunication", "truyền dẫn"],
    "System Administrator": ["sysadmin", "system admin", "system administrator", "linux admin", "windows admin", "quản trị hệ thống", "vận hành hệ thống", "hạ tầng cntt", "kỹ sư hạ tầng", "vận hành ứng dụng", "setup server", "streaming server"],
    "Solution Architect": ["solution architect", "software architect", "enterprise architect", "kiến trúc sư", "technical architect", "giải pháp số", "thiết kế giải pháp", "solutions delivery"],
    "Technical Lead": ["tech lead", "technical lead", "team lead", "engineering lead", "trưởng nhóm kỹ thuật", "lead developer", "engineering manager"],
    "ERP/SAP": ["sap consultant", "sap developer", "erp consultant", "oracle erp", "sap abap", "sap basis", "sap fico", "sap fi", "sap mm", "sap sd", "sap pp", "sap s4", "sap hana", "erp implementation", "t24", "sap system", "erp system", "vận hành erp"],
    "IT Support": ["it support", "helpdesk", "technical support", "hỗ trợ it", "desktop support", "it helpdesk", "application support", "hỗ trợ ứng dụng", "hỗ trợ vận hành", "fix lỗi", "debug", "sửa lỗi"],
    "Product Manager": ["product manager", "product owner", "quản lý sản phẩm", "phát triển sản phẩm"],
    "Project Manager": ["project manager", "scrum master", "quản lý dự án", "agile coach", "delivery manager", "pmo", "project coordinator", "program manager", "project admin", "trợ lý dự án"],
    "QA/Tester": ["qa engineer", "tester", "quality assurance", "test engineer", "automation test", "kiểm thử", "qc engineer", "sdet", "manual qa", "kiểm soát chất lượng", "qa executive", "system test"],
    "Business Analyst": ["business analyst", " ba ", "phân tích nghiệp vụ", "nghiệp vụ", "bussiness analyst", "ba sales", "ba system"],
    
    # UI/UX & Design
    "UI/UX Designer": ["ui/ux", "ux designer", "ui designer", "product designer", "ux/ui", "user experience", "user interface", "figma", "thiết kế giao diện", "visual designer"],
    "Graphic Designer": ["graphic designer", "thiết kế đồ họa", "illustrator", "photoshop", "3d designer", "3d max", "nhân viên thiết kế", "quay dựng", "autocad designer", "auto cad", "2d artist", "background artist", "cắt psd"],
    
    # Developer roles
    "Mobile Developer": ["mobile developer", "ios developer", "android developer", "flutter developer", "react native developer", "swift developer", "kotlin developer", "mobile app", "app android", "app ios"],
    "Frontend Developer": ["frontend developer", "front-end developer", "front end developer", "react developer", "vue developer", "angular developer", "web developer frontend", "ui developer", "làm fe", "electron", "cắt html", "html css"],
    "Backend Developer": ["backend developer", "back-end developer", "back end developer", "api developer", "server-side developer", "nodejs developer", "java developer", "python developer", "php developer", ".net developer", "golang developer", "phát triển ứng dụng", "rest api", "django", "laravel"],
    "Fullstack Developer": ["fullstack developer", "full-stack developer", "full stack developer", "fullstack engineer", "phát triển phần mềm fullstack", "full stack"],
    
    # Web Developer (generic)
    "Web Developer": ["web developer", "lập trình web", "website developer", "thiết kế web", "xây dựng web", "làm web", "trang web", "landing page", "wordpress developer", "theme wp", "plugin wordpress", "joomla", "prestashop", "magento", "xenforo", "woocommerce"],
    
    # Scripting/Automation
    "Automation Developer": ["bot telegram", "bot discord", "tool auto", "automation", "viết tool", "viết bot", "chrome extension", "extension", "add on", "tiện ích", "script", "crawl", "scraping", "auto comment", "auto post"],
    
    # Game Developer
    "Game Developer": ["game developer", "unity developer", "unreal developer", "game programmer", "web game", "game design"],
    
    # Other specific roles
    "Hardware Engineer": ["hardware engineer", "hardware design", "pcb design", "thiết kế phần cứng", "firmware engineer", "embedded", "kỹ sư phần cứng", "kỹ sư công nghiệp", "mạch điện", "động cơ"],
    "BrSE": ["brse", "bridge se", "cầu nối", "bridge engineer"],
    "CRM Specialist": ["crm manager", "crm specialist", "customer relationship", "crm and business"],
    "SEO Specialist": ["seo", "seo youtube", "cộng tác viên seo"],
    "Presales": ["presales", "pre-sales", "solution executive", "solutions consultant"],
    
    # Generic roles (lowest priority)
    "Software Engineer": ["software engineer", "kỹ sư phần mềm", "software developer", "phát triển phần mềm", "lập trình viên", "kỹ sư phát triển", "vision sw", "phát triển sw", "code c", "code java", "viết code", "lập trình"],
    "Blockchain Developer": ["blockchain developer", "smart contract", "solidity developer", "web3 developer", "bottrade", "coin"],
}

# Keywords để phân loại thêm từ "Other IT"
ADDITIONAL_ROLE_HINTS = {
    "Backend Developer": ["java", "python", "nodejs", "node.js", ".net", "c#", "php", "golang", "spring", "django", "laravel", "express", "asp.net"],
    "Frontend Developer": ["react", "vue", "angular", "javascript", "typescript", "html", "css", "nextjs", "nuxtjs", "jquery"],
    "Mobile Developer": ["ios", "android", "flutter", "react native", "swift", "kotlin", "mobile"],
    "Data Analyst": ["sql", "excel", "power bi", "tableau", "looker", "analytics", "báo cáo", "reporting"],
    "DevOps Engineer": ["docker", "kubernetes", "k8s", "jenkins", "terraform", "ansible", "aws", "azure", "gcp", "nginx"],
    "Data Scientist": ["tensorflow", "pytorch", "machine learning", "ai", "deep learning"],
    "Web Developer": ["wordpress", "php", "html", "website", "web app"],
}

# Non-IT roles để loại bỏ hoặc đánh dấu (chỉ check trong title, không check tags/description)
NON_IT_KEYWORDS = ["nhân sự", "tuyển dụng", "hành chính", "kế toán", "accountant", 
                   "chăm sóc khách hàng", "customer service"]

def classify_role(title, tags="", description=""):
    """Phân loại IT role với logic cải tiến"""
    title_lower = str(title).lower()
    combined = (str(title) + " " + str(tags) + " " + str(description)).lower()
    
    # Check if it's clearly a non-IT role (only check title)
    if any(kw in title_lower for kw in NON_IT_KEYWORDS):
        # But still check if it has strong IT indicators in title
        strong_it = ["developer", "engineer", "lập trình", "software", "data", "devops", "backend", "frontend", "fullstack", "it "]
        if not any(kw in title_lower for kw in strong_it):
            return "Non-IT"
    
    # First pass: exact keyword matching
    for role, keywords in ROLE_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            return role
    
    # Second pass: check additional hints for common roles
    dev_keywords = ["developer", "engineer", "lập trình", "programmer", "dev", "kỹ sư", "chuyên viên"]
    if any(kw in combined for kw in dev_keywords):
        for role, hints in ADDITIONAL_ROLE_HINTS.items():
            hint_count = sum(1 for hint in hints if hint in combined)
            if hint_count >= 2:
                return role
    
    # Fallback: check if it's IT-related at all
    it_keywords = ["it", "công nghệ", "phần mềm", "software", "tech", "developer", "engineer", "lập trình", "cntt", "data", "digital", "số hóa", "chuyển đổi số"]
    if any(kw in combined for kw in it_keywords):
        if "intern" in combined or "thực tập" in combined:
            return "IT Intern"
        if "fresher" in combined or "junior" in combined:
            return "Junior Developer"
        if "senior" in combined:
            return "Senior Developer"
        if "manager" in combined or "giám đốc" in combined or "trưởng" in combined:
            return "IT Manager"
        if "consultant" in combined or "tư vấn" in combined:
            return "IT Consultant"
        if "coordinator" in combined or "admin" in combined:
            return "IT Coordinator"
        return "Software Engineer"
    
    return "Other IT"


# === CHUẨN HÓA PROGRAMMING LANGUAGES ===
PROGRAMMING_LANGUAGES = [
    "Python", "Java", "JavaScript", "TypeScript", "C#", "C++", "Golang", "Go",
    "Ruby", "PHP", "Swift", "Kotlin", "Rust", "Scala", "Perl", "Dart",
    "Objective-C", "Shell", "Bash", "SQL", "HTML", "CSS", "SASS"
]

def extract_languages(text):
    if not text: return ""
    found = []
    text_lower = " " + text.lower() + " "
    for lang in PROGRAMMING_LANGUAGES:
        lang_lower = lang.lower()
        # Match whole word only
        if f" {lang_lower} " in text_lower or f" {lang_lower}," in text_lower or f",{lang_lower} " in text_lower or f"({lang_lower})" in text_lower:
            if lang not in found: found.append(lang)
    return ", ".join(found) if found else ""

# === CHUẨN HÓA TECHNOLOGIES ===
TECHNOLOGIES = [
    "React", "Vue", "Angular", "Node.js", "Express", "Django", "Flask", "FastAPI",
    "Spring", "Spring Boot", ".NET", "ASP.NET", "Laravel", "Rails",
    "Flutter", "React Native", "Docker", "Kubernetes", "AWS", "Azure", "GCP",
    "MongoDB", "PostgreSQL", "MySQL", "Redis", "Elasticsearch", "Kafka",
    "Jenkins", "GitLab CI", "GitHub Actions", "Terraform", "Ansible",
    "Linux", "Nginx", "Apache", "GraphQL", "REST API", "Microservices",
    "TensorFlow", "PyTorch", "Spark", "Hadoop", "Airflow"
]

def extract_technologies(text):
    if not text: return ""
    found = []
    text_lower = text.lower()
    for tech in TECHNOLOGIES:
        if tech.lower() in text_lower:
            if tech not in found: found.append(tech)
    return ", ".join(found) if found else ""

# === CHUẨN HÓA SALARY ===
def parse_salary(salary_text):
    """Parse salary text thành min/max (triệu VND/tháng)"""
    if not salary_text or salary_text == "N/A":
        return None, None
    
    text = salary_text.lower().replace(",", "").replace(".", "")
    
    # USD to VND (rough estimate: 1 USD = 25000 VND)
    usd_match = re.search(r'\$\s*(\d+)(?:\s*-\s*(\d+))?', salary_text)
    if usd_match:
        min_usd = int(usd_match.group(1))
        max_usd = int(usd_match.group(2)) if usd_match.group(2) else min_usd
        return round(min_usd * 25 / 1000, 1), round(max_usd * 25 / 1000, 1)  # Convert to triệu
    
    # Triệu VND
    vnd_match = re.search(r'(\d+)(?:\s*-\s*(\d+))?\s*(?:tr|triệu)', text)
    if vnd_match:
        min_vnd = int(vnd_match.group(1))
        max_vnd = int(vnd_match.group(2)) if vnd_match.group(2) else min_vnd
        return min_vnd, max_vnd
    
    # Số triệu không có đơn vị rõ ràng
    num_match = re.search(r'(\d+)\s*-\s*(\d+)', text)
    if num_match:
        min_val = int(num_match.group(1))
        max_val = int(num_match.group(2))
        # Nếu số nhỏ hơn 100, có thể là triệu
        if min_val < 100 and max_val < 100:
            return min_val, max_val
    
    return None, None

# === CHUẨN HÓA NGÀY ===
def parse_date(date_text, scrape_date):
    """Parse date text thành YYYY-MM-DD"""
    if not date_text or date_text == "N/A":
        # Fallback to scrape date
        if scrape_date:
            return scrape_date.split()[0] if " " in scrape_date else scrape_date
        return None
    
    text = date_text.lower().strip()
    
    # "Hôm nay", "Hôm qua"
    if "hôm nay" in text or "today" in text:
        return datetime.now().strftime("%Y-%m-%d")
    if "hôm qua" in text or "yesterday" in text:
        from datetime import timedelta
        return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # DD/MM/YYYY or DD-MM-YYYY
    date_match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', date_text)
    if date_match:
        day, month, year = date_match.groups()
        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    
    # YYYY-MM-DD (already formatted)
    if re.match(r'\d{4}-\d{2}-\d{2}', date_text):
        return date_text[:10]
    
    return scrape_date.split()[0] if scrape_date and " " in scrape_date else None


# === TẠO DB OUTPUT ===
def create_output_db():
    conn = sqlite3.connect(OUTPUT_DB)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            JobID TEXT PRIMARY KEY,
            Title TEXT,
            Company TEXT,
            CompanyImageURL TEXT,
            Location TEXT,
            City TEXT,
            SalaryText TEXT,
            SalaryMin REAL,
            SalaryMax REAL,
            ITRoleType TEXT,
            ProgrammingLanguages TEXT,
            Technologies TEXT,
            Tags TEXT,
            Description TEXT,
            PostDate TEXT,
            ScrapeDate TEXT,
            Source TEXT,
            JobType TEXT
        )
    ''')
    conn.commit()
    return conn, cursor

# === IMPORT TỪ VIETNAMWORKS/CAREERVIET (Schema mới) ===
def import_standard_db(db_path, source_name, output_cursor):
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
        post_date = data.get("PostDate", "")
        scrape_date = data.get("ScrapeDate", "")
        
        # Chuẩn hóa
        city = normalize_city(location)
        description = str(data.get("Description", "") or "")
        role = classify_role(title, tags, description)
        langs = extract_languages(title + " " + tags + " " + description)
        techs = extract_technologies(title + " " + tags + " " + description)
        salary_min, salary_max = parse_salary(salary_text)
        parsed_date = parse_date(post_date, scrape_date)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                data.get("CompanyImageURL", ""),
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                langs,
                techs,
                tags,
                data.get("Description", ""),
                parsed_date,
                scrape_date,
                source_name,
                "Full-time"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

# === IMPORT TỪ CAREERVIET V3 (Schema mới với Skills) ===
def import_careerviet_v3(db_path, output_cursor):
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
        skills = data.get("Skills", "")  # CareerViet v3 dùng Skills thay vì Tags
        location = data.get("Location", "")
        salary_text = data.get("Salary", "")
        post_date = data.get("PostDate", "")
        scrape_date = data.get("ScrapeDate", "")
        description = data.get("Description", "")
        
        # Chuẩn hóa
        city = normalize_city(location)
        role = classify_role(title, skills + " " + description)
        langs = extract_languages(title + " " + skills + " " + description)
        techs = extract_technologies(title + " " + skills + " " + description)
        salary_min, salary_max = parse_salary(salary_text)
        parsed_date = parse_date(post_date, scrape_date)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                "",  # No CompanyImageURL
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                langs,
                techs,
                skills,
                description[:2000] if description else "",
                parsed_date,
                scrape_date,
                "Careerviet",
                "Full-time"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

# === IMPORT TỪ TOPCV (Schema cũ) ===
def import_topcv(db_path, output_cursor):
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
        post_date = data.get("PostDate", "")
        scrape_date = data.get("ScrapeDate", "")
        
        city = normalize_city(location)
        description = str(data.get("Description", "") or "")
        role = classify_role(title, tags, description)
        langs = extract_languages(title + " " + tags + " " + description)
        techs = extract_technologies(title + " " + tags + " " + description)
        salary_min, salary_max = parse_salary(salary_text)
        parsed_date = parse_date(post_date, scrape_date)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                data.get("Company", ""),
                "",  # No image
                location,
                city,
                salary_text,
                salary_min,
                salary_max,
                role,
                langs,
                techs,
                tags,
                "",  # No description
                parsed_date,
                scrape_date,
                "TopCV",
                "Full-time"
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count

# === IMPORT TỪ VLANCE (Freelance) ===
def import_vlance(db_path, output_cursor):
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
        skills = data.get("Skills", "")
        location = data.get("Location", "")
        budget = data.get("BudgetText", "")
        scrape_date = data.get("ScrapeDate", "")
        description = data.get("JobDescription", "")
        
        city = normalize_city(location)
        role = classify_role(title, skills, str(description))
        langs = extract_languages(title + " " + skills + " " + str(description))
        techs = extract_technologies(title + " " + skills + " " + str(description))
        salary_min, salary_max = parse_salary(budget)
        
        try:
            output_cursor.execute('''
                INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                data.get("JobID"),
                title,
                "",  # No company for freelance
                data.get("ClientURL", ""),
                location,
                city,
                budget,
                salary_min,
                salary_max,
                role,
                langs,
                techs,
                skills,
                description[:2000] if description else "",
                scrape_date.split()[0] if scrape_date else None,
                scrape_date,
                "VLance",
                data.get("JobType", "Freelance")
            ))
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    return count


# === MAIN ===
def main():
    print("=" * 60)
    print("NORMALIZE & MERGE ALL JOB DATABASES")
    print("=" * 60)
    
    # Xóa DB cũ nếu có
    if os.path.exists(OUTPUT_DB):
        os.remove(OUTPUT_DB)
        print(f"Đã xóa DB cũ: {OUTPUT_DB}")
    
    conn, cursor = create_output_db()
    total = 0
    
    # Import từng nguồn
    print("\n[1/4] Importing Vietnamworks...")
    count = import_standard_db(
        os.path.join(PROJECT_ROOT, 'db', 'vietnamworks', 'it_jobs.db'),
        "Vietnamworks", cursor
    )
    print(f"  -> {count} jobs")
    total += count
    
    print("\n[2/4] Importing Careerviet...")
    count = import_careerviet_v3(
        os.path.join(PROJECT_ROOT, 'db', 'careerviet', 'it_jobs_new.db'),
        cursor
    )
    print(f"  -> {count} jobs")
    total += count
    
    print("\n[3/4] Importing TopCV...")
    count = import_topcv(
        os.path.join(PROJECT_ROOT, 'db', 'topcv', 'it_jobs.db'),
        cursor
    )
    print(f"  -> {count} jobs")
    total += count
    
    print("\n[4/4] Importing VLance...")
    count = import_vlance(
        os.path.join(PROJECT_ROOT, 'db', 'vlance', 'it_jobs.db'),
        cursor
    )
    print(f"  -> {count} jobs")
    total += count
    
    conn.commit()
    
    # Thống kê
    print("\n" + "=" * 60)
    print("THỐNG KÊ SAU KHI CHUẨN HÓA")
    print("=" * 60)
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    print(f"Tổng số jobs: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT Source, COUNT(*) FROM jobs GROUP BY Source")
    print("\nTheo nguồn:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT City, COUNT(*) FROM jobs GROUP BY City ORDER BY COUNT(*) DESC LIMIT 10")
    print("\nTop 10 thành phố:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT ITRoleType, COUNT(*) FROM jobs GROUP BY ITRoleType ORDER BY COUNT(*) DESC LIMIT 10")
    print("\nTop 10 IT Role:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")
    
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE SalaryMin IS NOT NULL")
    print(f"\nJobs có salary data: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT AVG(SalaryMin), AVG(SalaryMax) FROM jobs WHERE SalaryMin IS NOT NULL")
    avg = cursor.fetchone()
    if avg[0]:
        print(f"Salary trung bình: {avg[0]:.1f} - {avg[1]:.1f} triệu")
    
    conn.close()
    print(f"\n✓ Đã lưu vào: {OUTPUT_DB}")

if __name__ == "__main__":
    main()
