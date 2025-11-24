import sqlite3

con = sqlite3.connect("banco.db")
cur = con.cursor()

cur.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0;")

con.commit()
con.close()

print("Columna is_admin agregada ✔")
