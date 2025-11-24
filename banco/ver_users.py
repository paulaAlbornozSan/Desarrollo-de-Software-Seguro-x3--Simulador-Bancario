import sqlite3

con = sqlite3.connect("banco.db")
cur = con.cursor()

cur.execute("SELECT id, nombre, email, is_admin FROM users;")
print(cur.fetchall())

con.close()
