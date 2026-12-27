
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "users.db"

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type = 'table'
""")

tables = cursor.fetchall()

print("Database tables:")

for table in tables:
    print(table[0])

connection.close()
