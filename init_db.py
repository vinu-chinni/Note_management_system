
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "notes.db")
SCHEMA = os.path.join(BASE_DIR, "schema.sql")

conn = sqlite3.connect(DATABASE)

with open(SCHEMA, "r") as file:
    conn.executescript(file.read())

conn.commit()
conn.close()

print("Database and tables created successfully!")
