import sqlite3
conn = sqlite3.connect('db/all_jobs_normalized.db')
cursor = conn.cursor()

# Check sample titles from VLance
print('=== MẪU VLANCE (xem có phải IT không) ===')
cursor.execute("SELECT Title FROM jobs WHERE Source='VLance' ORDER BY RANDOM() LIMIT 10")
for row in cursor.fetchall():
    print(f'  - {row[0][:80]}')

print()
print('=== MẪU VIETNAMWORKS ===')
cursor.execute("SELECT Title, ProgrammingLanguages FROM jobs WHERE Source='Vietnamworks' LIMIT 5")
for row in cursor.fetchall():
    print(f'  - {row[0][:60]} | {row[1]}')

print()
print('=== CHECK R LANGUAGE - có thể bị match sai ===')
cursor.execute("SELECT Title, ProgrammingLanguages FROM jobs WHERE ProgrammingLanguages LIKE '%R%' LIMIT 10")
for row in cursor.fetchall():
    print(f'  - {row[0][:50]} | Langs: {row[1]}')

print()
print('=== VLANCE - có bao nhiêu là IT thực sự? ===')
cursor.execute("SELECT ITRoleType, COUNT(*) FROM jobs WHERE Source='VLance' GROUP BY ITRoleType ORDER BY COUNT(*) DESC")
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}')
