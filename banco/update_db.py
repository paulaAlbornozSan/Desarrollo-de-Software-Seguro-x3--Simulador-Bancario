import sqlite3

conn = sqlite3.connect("banco.db")
cur = conn.cursor()

# Agregar columna para admins
try:
    cur.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0;")
    print("Columna is_admin agregada")
except:
    print("La columna ya existe")

# Convertir un usuario en admin
cur.execute("UPDATE users SET is_admin = 1 WHERE email = 'admin@correo.com';")

conn.commit()
conn.close()

print("Listo!")
