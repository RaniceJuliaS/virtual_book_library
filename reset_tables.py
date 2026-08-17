import sqlite3
conn = sqlite3.connect('your_database.db')
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_title TEXT NOT NULL,
    username TEXT NOT NULL,
    review TEXT NOT NULL,
    rating INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

cursor.execute('DROP TABLE IF EXISTS wishlist')

cursor.execute('''
CREATE TABLE wishlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    title TEXT,
    author TEXT,
    cover_id TEXT
)
''')
conn.commit()
conn.close()
print("Tables created or reset successfully.")
