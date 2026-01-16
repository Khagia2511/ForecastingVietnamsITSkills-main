import sqlite3
conn = sqlite3.connect('db/careerviet/it_jobs.db')
c = conn.cursor()
c.execute('SELECT COUNT(*) FROM jobs')
print(f'Total: {c.fetchone()[0]}')
c.execute("SELECT COUNT(*) FROM jobs WHERE Skills IS NOT NULL AND Skills != ''")
print(f'With skills: {c.fetchone()[0]}')
c.execute("SELECT Title, Skills FROM jobs WHERE Skills != '' LIMIT 5")
for row in c.fetchall():
    print(f'  {row[0][:40]} | {row[1][:50] if row[1] else "N/A"}')
