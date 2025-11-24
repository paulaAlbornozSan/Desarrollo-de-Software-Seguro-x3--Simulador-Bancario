import sqlite3

con = sqlite3.connect("banco.db")
cur = con.cursor()

cur.execute("PRAGMA table_info(users);")
print(cur.fetchall())

con.close()
