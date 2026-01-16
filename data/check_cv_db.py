import sqlite3
import os

for db in ['db/careerviet/it_jobs.db', 'db/careerviet/it_jobs_new.db']:
    if os.path.exists(db):
        conn = sqlite3.connect(db)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM jobs')
        total = c.fetchone()[0]
        c.execute('PRAGMA table_info(jobs)')
        cols = [col[1] for col in c.fetchall()]
        print(f'{db}: {total} jobs')
        print(f'Columns: {cols}')
        
        if total > 0:
            c.execute('SELECT Title, Skills, Description FROM jobs LIMIT 3')
            for row in c.fetchall():
                title = row[0][:50] if row[0] else 'N/A'
                skills = row[1][:100] if row[1] else 'EMPTY'
                desc = row[2][:100] if row[2] else 'EMPTY'
                print(f'\n  Title: {title}')
                print(f'  Skills: {skills}')
                print(f'  Desc: {desc}')
        conn.close()
        print()
