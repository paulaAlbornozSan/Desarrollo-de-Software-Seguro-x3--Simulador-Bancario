import sqlite3

con = sqlite3.connect("banco.db")
cur = con.cursor()

cur.execute("DROP TABLE IF EXISTS clientes;")
con.commit()
con.close()

print("🔥 Tabla 'clientes' eliminada con éxito.")
