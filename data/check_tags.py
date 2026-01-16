import sqlite3

# Check tags từ mỗi nguồn
dbs = [
    ("db/vietnamworks/it_jobs.db", "VIETNAMWORKS", "Tags"),
    ("db/careerviet/it_jobs.db", "CAREERVIET", "Tags"),
    ("db/topcv/it_jobs.db", "TOPCV", "Tags"),
]

for db_path, name, tag_col in dbs:
    print(f"\n{'='*60}")
    print(f"{name} - Sample Tags")
    print('='*60)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT Title, {tag_col} FROM jobs LIMIT 10")
    
    for row in cursor.fetchall():
        title = row[0][:40] if row[0] else "N/A"
        tags = row[1] if row[1] else "N/A"
        print(f"Title: {title}")
        print(f"Tags: {tags}")
        print()
    
    conn.close()

# Check VLance skills
print(f"\n{'='*60}")
print("VLANCE - Sample Skills")
print('='*60)

conn = sqlite3.connect("db/vlance/it_jobs.db")
cursor = conn.cursor()
cursor.execute("SELECT Title, Skills FROM jobs WHERE Skills != '[]' LIMIT 10")

for row in cursor.fetchall():
    title = row[0][:40] if row[0] else "N/A"
    skills = row[1] if row[1] else "N/A"
    print(f"Title: {title}")
    print(f"Skills: {skills}")
    print()

conn.close()
