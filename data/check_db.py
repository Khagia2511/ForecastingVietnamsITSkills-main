import sqlite3
import os

# Check all databases
db_files = [
    'db/topcv/it_jobs_final.db',
    'db/careerviet/it_jobs_final.db', 
    'db/vietnamworks/it_jobs_final.db',
    'db/vlance/it_jobs.db'
]

for db_file in db_files:
    if os.path.exists(db_file):
        print(f"\n=== {db_file} ===")
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Get tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        print(f"Tables: {tables}")
        
        # Get schema
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table[0]})")
            columns = cursor.fetchall()
            print(f"\nColumns in {table[0]}:")
            for col in columns:
                print(f"  - {col[1]} ({col[2]})")
        
        # Count records
        cursor.execute("SELECT COUNT(*) FROM jobs")
        count = cursor.fetchone()[0]
        print(f"\nTotal records: {count}")
        
        # Sample data
        cursor.execute("SELECT * FROM jobs LIMIT 1")
        sample = cursor.fetchone()
        if sample:
            print(f"\nSample record:")
            for i, col in enumerate(columns):
                val = str(sample[i])[:100] if sample[i] else 'NULL'
                print(f"  {col[1]}: {val}")
        
        conn.close()
    else:
        print(f"\n{db_file} - NOT FOUND")
