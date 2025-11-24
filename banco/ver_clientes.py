import sqlite3

conn = sqlite3.connect("banco.db")
cur = conn.cursor()

cur.execute("SELECT id, nombre, cedula FROM clientes")
print(cur.fetchall())

conn.close()
