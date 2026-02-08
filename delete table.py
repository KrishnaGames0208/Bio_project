import sqlite3

conn = sqlite3.connect('portfolios.db')
cursor = conn.cursor()
cursor.execute('delete from portfolio where id = 9')
conn.commit()