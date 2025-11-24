import sqlite3

schema = """
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS clientes;
DROP TABLE IF EXISTS productos;
DROP TABLE IF EXISTS transacciones;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT,
    email TEXT UNIQUE,
    password TEXT,
    totp_secret TEXT,
    totp_enabled INTEGER DEFAULT 0,
    is_admin INTEGER DEFAULT 0
);

CREATE TABLE clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    cedula TEXT NOT NULL UNIQUE,
    correo TEXT NOT NULL,
    telefono TEXT NOT NULL,
    fecha_nacimiento TEXT NOT NULL,
    direccion TEXT NOT NULL,
    ocupacion TEXT NOT NULL,
    estado_civil TEXT NOT NULL
);

CREATE TABLE productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER,
    tipo TEXT,
    numero_cuenta TEXT,
    saldo REAL DEFAULT 0,
    FOREIGN KEY(cliente_id) REFERENCES clientes(id)
);

CREATE TABLE transacciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id INTEGER,
    tipo TEXT,
    monto REAL,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(producto_id) REFERENCES productos(id)
);
"""

def init_db():
    con = sqlite3.connect("banco.db")
    con.executescript(schema)
    con.close()
    print("🔥 Base de datos recreada correctamente!")

if __name__ == "__main__":
    init_db()
