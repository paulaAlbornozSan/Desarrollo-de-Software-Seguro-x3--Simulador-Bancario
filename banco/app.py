from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import pyotp
import qrcode
import io
import base64

app = Flask(__name__)
app.secret_key = "super_secret_key"


# -------------------------------
# Helpers
# -------------------------------

def db():
    return sqlite3.connect("banco.db", check_same_thread=False)


def get_user():
    if "user_id" in session:
        con = db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE id=?", (session["user_id"],))
        return cur.fetchone()
    return None


# -------------------------------
# Test API
# -------------------------------

@app.route("/test", methods=["GET"])
def test():
    return jsonify({"msg": "API activa 🔥"}), 200


# -------------------------------
# Registro
# -------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form["nombre"]
        email = request.form["email"]
        password = request.form["password"]

        con = db()
        cur = con.cursor()

        cur.execute("""
            INSERT INTO users (nombre, email, password, totp_enabled)
            VALUES (?, ?, ?, 0)
        """, (nombre, email, password))

        con.commit()
        con.close()

        return redirect("/login")

    return render_template("register.html")


# -------------------------------
# Login
# -------------------------------

@app.route("/", methods=["GET"])
def index():
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = db()
        cur = conn.cursor()
        cur.execute("SELECT id, password, is_admin FROM users WHERE email=?", (email,))

        user = cur.fetchone()

        if not user:
            return "❌ Usuario no encontrado"

        user_id, hashed_pw, is_admin = user

        if check_password_hash(hashed_pw, password):
            if is_admin != 1:
                return "⛔ Solo administradores pueden iniciar sesión"
            
            session["user_id"] = user_id
            return redirect("/admin_panel")
        else:
            return "❌ Contraseña incorrecta"

    return render_template("login.html")

@app.route("/admin_panel")
def admin_panel():
    if "user_id" not in session:
        return redirect("/login")

    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT is_admin FROM users WHERE id=?", (session["user_id"],))
    admin = cur.fetchone()

    if not admin or admin[0] != 1:
        return "⛔ No tienes permisos"

    return render_template("admin_panel.html")


@app.route("/crear_cliente", methods=["GET", "POST"])
def crear_cliente():

    # Si es GET → mostrar el formulario
    if request.method == "GET":
        return render_template("crear_cliente.html")

    # Si es POST → procesar datos del formulario
    nombre = request.form["nombre"]
    cedula = request.form["cedula"]
    correo = request.form["correo"]
    telefono = request.form["telefono"]
    fecha_nacimiento = request.form["fecha_nacimiento"]
    direccion = request.form["direccion"]
    ocupacion = request.form["ocupacion"]
    estado_civil = request.form["estado_civil"]

    conn = sqlite3.connect("banco.db")
    cursor = conn.cursor()

    # Validar si ya existe
    cursor.execute("SELECT * FROM clientes WHERE cedula = ?", (cedula,))
    existe = cursor.fetchone()

    if existe:
        conn.close()
        return "Ya existe un cliente con esa cédula", 400

    # Insertar cliente
    cursor.execute("""
        INSERT INTO clientes 
        (nombre, cedula, correo, telefono, fecha_nacimiento, direccion, ocupacion, estado_civil)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        nombre, cedula, correo, telefono,
        fecha_nacimiento, direccion, ocupacion, estado_civil
    ))

    conn.commit()
    conn.close()

    # Página de confirmación
    return render_template("cliente_creado.html")






# -------------------------------
# Verificar 2FA
# -------------------------------

@app.route("/verify_2fa", methods=["GET", "POST"])
def verify_2fa():
    if request.method == "POST":
        codigo = request.form["codigo"]
        user_id = session.get("pending_user")

        con = db()
        cur = con.cursor()
        cur.execute("SELECT totp_secret FROM users WHERE id=?", (user_id,))
        secret = cur.fetchone()[0]

        totp = pyotp.TOTP(secret)
        if totp.verify(codigo):
            session["user_id"] = user_id
            session.pop("pending_user")
            return redirect("/dashboard")

        return "Código incorrecto"

    return render_template("activar_2fa.html", modo="verificar")


# -------------------------------
# Activar 2FA
# -------------------------------

@app.route("/activar_2fa")
def activar_2fa():
    user = get_user()
    if not user:
        return redirect("/login")

    secret = pyotp.random_base32()
    session["new_secret"] = secret

    totp_uri = pyotp.TOTP(secret).provisioning_uri(
        name=user[2], issuer_name="Simulador Bancario"
    )

    qr = qrcode.make(totp_uri)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return render_template("activar_2fa.html", qr=qr_base64, modo="activar")


@app.route("/confirmar_2fa", methods=["POST"])
def confirmar_2fa():
    codigo = request.form["codigo"]
    secret = session["new_secret"]
    totp = pyotp.TOTP(secret)

    if totp.verify(codigo):
        user = get_user()

        con = db()
        cur = con.cursor()
        cur.execute("""
            UPDATE users SET totp_secret=?, totp_enabled=1 WHERE id=?
        """, (secret, user[0]))

        con.commit()
        session.pop("new_secret")
        return redirect("/dashboard")

    return "Código inválido"


# -------------------------------
# Dashboard
# -------------------------------

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    con = db()
    cur = con.cursor()
    cur.execute("""
    SELECT id, tipo, numero_cuenta, saldo
    FROM productos
    WHERE cliente_id = ?
    """, (session["user_id"],))

    productos = cur.fetchall()
    con.close()

    return render_template("dashboard.html", productos=productos)


# -------------------------------
# Crear producto bancario
# -------------------------------

@app.route("/crear_producto", methods=["GET", "POST"])
def crear_producto():
    if request.method == "POST":

        cliente_id = request.form["cliente_id"]   # ← IMPORTANTE

        conn = db()
        cur = conn.cursor()

        cur.execute("SELECT id FROM clientes WHERE id=?", (cliente_id,))
        cliente = cur.fetchone()

        if not cliente:
            return "Cliente no encontrado", 400

        tipo = request.form["tipo"]
        numero_cuenta = request.form["numero_cuenta"]
        saldo = request.form["saldo"]

        cur.execute("""
            INSERT INTO productos (cliente_id, tipo, numero_cuenta, saldo)
            VALUES (?, ?, ?, ?)
        """, (cliente_id, tipo, numero_cuenta, saldo))

        conn.commit()
        return "Producto creado con éxito"

    return render_template("crear_producto.html")




# -------------------------------
# Detalle de producto
# -------------------------------

@app.route("/producto/<int:id>")
def producto(id):
    con = db()
    cur = con.cursor()

    cur.execute("SELECT * FROM productos WHERE id=?", (id,))
    producto = cur.fetchone()

    cur.execute("""
        SELECT tipo, monto, fecha
        FROM transacciones
        WHERE producto_id=?
        ORDER BY fecha DESC
    """, (id,))
    trans = cur.fetchall()

    return render_template("producto_detalle.html", producto=producto, trans=trans)


# -------------------------------
# Formulario mover dinero
# -------------------------------

@app.route("/transaccion/<int:producto_id>", methods=["GET", "POST"])
def transaccion(producto_id):
    con = db()
    cur = con.cursor()

    cur.execute("SELECT id, tipo, numero_cuenta, saldo FROM productos WHERE id=?", (producto_id,))
    producto = cur.fetchone()

    if not producto:
        return "Producto no encontrado", 404

    if request.method == "POST":
        monto = float(request.form["monto"])
        tipo = request.form["tipo"]

        if tipo == "consignar":
            nuevo_saldo = producto[3] + monto
            trans_tipo = "consignación"
        else:
            if producto[3] < monto:
                return "Saldo insuficiente"
            nuevo_saldo = producto[3] - monto
            trans_tipo = "retiro"

        cur.execute("UPDATE productos SET saldo=? WHERE id=?", (nuevo_saldo, producto_id))
        cur.execute("""
            INSERT INTO transacciones (producto_id, tipo, monto)
            VALUES (?, ?, ?)
        """, (producto_id, trans_tipo, monto))

        con.commit()
        return redirect("/dashboard")

    return render_template("transaccion.html", producto=producto)


# -------------------------------
# Logout
# -------------------------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# -------------------------------
# RUN
# -------------------------------

if __name__ == "__main__":
    app.run(debug=True)

