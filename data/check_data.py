import sqlite3

conn = sqlite3.connect('db/all_jobs_normalized.db')
cursor = conn.cursor()

print('=== TỔNG QUAN DATABASE ===')
cursor.execute('SELECT COUNT(*) FROM jobs')
print(f'Tổng số jobs: {cursor.fetchone()[0]}')

print('\n=== PHÂN BỐ THEO NGUỒN ===')
cursor.execute('SELECT Source, COUNT(*) as cnt FROM jobs GROUP BY Source ORDER BY cnt DESC')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]} jobs')

print('\n=== PHÂN BỐ THEO ROLE ===')
cursor.execute('SELECT ITRoleType, COUNT(*) as cnt FROM jobs GROUP BY ITRoleType ORDER BY cnt DESC LIMIT 15')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]} jobs')

print('\n=== PHÂN BỐ THEO THÀNH PHỐ ===')
cursor.execute('SELECT City, COUNT(*) as cnt FROM jobs WHERE City IS NOT NULL GROUP BY City ORDER BY cnt DESC LIMIT 10')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]} jobs')

print('\n=== SALARY DATA ===')
cursor.execute('SELECT COUNT(*) FROM jobs WHERE SalaryMin IS NOT NULL OR SalaryMax IS NOT NULL')
print(f'Jobs có salary: {cursor.fetchone()[0]}')
cursor.execute('SELECT AVG(SalaryMin), AVG(SalaryMax), MIN(SalaryMin), MAX(SalaryMax) FROM jobs WHERE SalaryMin > 0')
row = cursor.fetchone()
if row[0]:
    print(f'SalaryMin: avg={row[0]:.1f}, min={row[2]}, max={row[3]}')

print('\n=== PROGRAMMING LANGUAGES ===')
cursor.execute('SELECT ProgrammingLanguages FROM jobs WHERE ProgrammingLanguages IS NOT NULL LIMIT 20')
langs = {}
for row in cursor.fetchall():
    if row[0]:
        for lang in row[0].split(','):
            lang = lang.strip()
            if lang:
                langs[lang] = langs.get(lang, 0) + 1

# Count all
cursor.execute('SELECT ProgrammingLanguages FROM jobs WHERE ProgrammingLanguages IS NOT NULL')
all_langs = {}
for row in cursor.fetchall():
    if row[0]:
        for lang in row[0].split(','):
            lang = lang.strip()
            if lang:
                all_langs[lang] = all_langs.get(lang, 0) + 1

sorted_langs = sorted(all_langs.items(), key=lambda x: x[1], reverse=True)[:15]
for lang, cnt in sorted_langs:
    print(f'  {lang}: {cnt}')

print('\n=== MẪU DATA TỪ MỖI NGUỒN ===')
for source in ['vietnamworks', 'careerviet', 'topcv', 'vlance']:
    print(f'\n--- {source.upper()} ---')
    cursor.execute(f"SELECT Title, Company, City, ITRoleType, ProgrammingLanguages, SalaryMin, SalaryMax FROM jobs WHERE Source='{source}' LIMIT 3")
    for row in cursor.fetchall():
        title = row[0][:50] if row[0] else 'N/A'
        company = row[1][:25] if row[1] else 'N/A'
        print(f'  Title: {title}')
        print(f'  Company: {company} | City: {row[2]} | Role: {row[3]}')
        print(f'  Languages: {row[4][:50] if row[4] else "N/A"}')
        print(f'  Salary: {row[5]} - {row[6]} triệu')
        print()

conn.close()
