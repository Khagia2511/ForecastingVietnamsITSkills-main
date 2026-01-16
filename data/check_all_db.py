import sqlite3
import os

def check_db(db_path, name):
    if not os.path.exists(db_path):
        print(f"\n❌ {name}: FILE NOT FOUND")
        return None
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get schema
    cursor.execute("PRAGMA table_info(jobs)")
    cols = [col[1] for col in cursor.fetchall()]
    
    # Get count
    cursor.execute("SELECT COUNT(*) FROM jobs")
    count = cursor.fetchone()[0]
    
    print(f"\n{'='*60}")
    print(f"📁 {name}")
    print(f"{'='*60}")
    print(f"Path: {db_path}")
    print(f"Records: {count}")
    print(f"Columns: {cols}")
    
    # Sample data
    cursor.execute("SELECT * FROM jobs LIMIT 3")
    rows = cursor.fetchall()
    
    print(f"\n--- MẪU DATA ---")
    for i, row in enumerate(rows):
        print(f"\nRecord {i+1}:")
        for j, col in enumerate(cols):
            val = row[j]
            if val and len(str(val)) > 100:
                val = str(val)[:100] + "..."
            print(f"  {col}: {val}")
    
    # Check data quality
    print(f"\n--- CHẤT LƯỢNG DATA ---")
    
    # Check Title
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE Title IS NULL OR Title = ''")
    empty_title = cursor.fetchone()[0]
    print(f"  Title rỗng: {empty_title}/{count} ({empty_title*100/count:.1f}%)")
    
    # Check if has ProgrammingLanguages or similar
    if 'ProgrammingLanguages' in cols:
        cursor.execute("SELECT COUNT(*) FROM jobs WHERE ProgrammingLanguages IS NOT NULL AND ProgrammingLanguages != ''")
        has_lang = cursor.fetchone()[0]
        print(f"  Có ProgrammingLanguages: {has_lang}/{count} ({has_lang*100/count:.1f}%)")
    
    if 'Tags' in cols:
        cursor.execute("SELECT COUNT(*) FROM jobs WHERE Tags IS NOT NULL AND Tags != ''")
        has_tags = cursor.fetchone()[0]
        print(f"  Có Tags: {has_tags}/{count} ({has_tags*100/count:.1f}%)")
    
    if 'Skills' in cols:
        cursor.execute("SELECT COUNT(*) FROM jobs WHERE Skills IS NOT NULL AND Skills != '' AND Skills != '[]'")
        has_skills = cursor.fetchone()[0]
        print(f"  Có Skills: {has_skills}/{count} ({has_skills*100/count:.1f}%)")
    
    # Check Salary
    salary_col = None
    for col in ['Salary', 'SalaryText', 'BudgetText']:
        if col in cols:
            salary_col = col
            break
    
    if salary_col:
        cursor.execute(f"SELECT COUNT(*) FROM jobs WHERE {salary_col} IS NOT NULL AND {salary_col} != '' AND {salary_col} != 'N/A'")
        has_salary = cursor.fetchone()[0]
        print(f"  Có {salary_col}: {has_salary}/{count} ({has_salary*100/count:.1f}%)")
    
    # Check Location
    if 'Location' in cols:
        cursor.execute("SELECT COUNT(*) FROM jobs WHERE Location IS NOT NULL AND Location != '' AND Location != 'N/A'")
        has_loc = cursor.fetchone()[0]
        print(f"  Có Location: {has_loc}/{count} ({has_loc*100/count:.1f}%)")
    
    # Check Company
    if 'Company' in cols:
        cursor.execute("SELECT COUNT(*) FROM jobs WHERE Company IS NOT NULL AND Company != ''")
        has_company = cursor.fetchone()[0]
        print(f"  Có Company: {has_company}/{count} ({has_company*100/count:.1f}%)")
    
    conn.close()
    return count

# Check all DBs
print("KIỂM TRA TẤT CẢ DATABASE")
print("="*60)

dbs = [
    ("db/vietnamworks/it_jobs.db", "VIETNAMWORKS"),
    ("db/careerviet/it_jobs.db", "CAREERVIET"),
    ("db/topcv/it_jobs.db", "TOPCV"),
    ("db/vlance/it_jobs.db", "VLANCE"),
]

results = {}
for path, name in dbs:
    count = check_db(path, name)
    results[name] = count

print("\n" + "="*60)
print("TỔNG KẾT")
print("="*60)
for name, count in results.items():
    status = "✅" if count and count > 100 else "⚠️" if count else "❌"
    print(f"{status} {name}: {count or 0} records")
