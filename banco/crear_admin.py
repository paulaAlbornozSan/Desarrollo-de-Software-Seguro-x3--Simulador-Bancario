import sqlite3
from werkzeug.security import generate_password_hash

con = sqlite3.connect("banco.db")
cur = con.cursor()

# Borrar admin anterior si existe
cur.execute("DELETE FROM users WHERE email = 'admin@admin.com'")

# Crear hash seguro
hashed = generate_password_hash("1234")

# Insertar el admin correcto
cur.execute("""
INSERT INTO users (nombre, email, password, is_admin, totp_enabled)
VALUES (?, ?, ?, ?, ?)
""", ("Admin", "admin@admin.com", hashed, 1, 0))

con.commit()
con.close()

print("🔥 Admin creado con contraseña hasheada")

