from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secretkey"

# Initialize database
def init_db():
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    # Admin stock table
    c.execute('''
        CREATE TABLE IF NOT EXISTS stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            image TEXT,
            quantity INTEGER,
            price REAL,
            product_id TEXT,
            expiry TEXT
        )
    ''')
    # Users
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            age INTEGER,
            mobile TEXT,
            dob TEXT,
            location TEXT,
            email TEXT UNIQUE,
            password TEXT
        )
    ''')
    # Requests from users
    c.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            stock_id INTEGER,
            quantity INTEGER,
            supply_date TEXT,
            status TEXT
        )
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS queries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        location TEXT,
        mobile TEXT,
        query TEXT
    )
''')

    conn.commit()
    conn.close()

init_db()


from flask_mail import Mail, Message

# Mail setup
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USERNAME'] = 'daminmain@gmail.com'
app.config['MAIL_PASSWORD'] = 'kpqtxqskedcykwjz'  # Use App Password if 2FA is on
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False

mail = Mail(app)



# Admin login
@app.route("/admin_login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form['username'] == "admin" and request.form['password'] == "admin123":
            session['admin'] = True
            return redirect("/add")
        else:
            return render_template("login.html", error="Invalid Credentials")
    return render_template("login.html")

@app.route("/")
def home():
    return render_template("index.html")

# Add stock
@app.route("/add", methods=["GET", "POST"])
def add_stock():
    if not session.get('admin'):
        return redirect("/")
    if request.method == "POST":
        data = (
            request.form['name'],
            request.form['image'],
            int(request.form['quantity']),
            float(request.form['price']),
            request.form['product_id'],
            request.form['expiry']
        )
        conn = sqlite3.connect('stock.db')
        c = conn.cursor()
        c.execute("INSERT INTO stocks (name, image, quantity, price, product_id, expiry) VALUES (?, ?, ?, ?, ?, ?)", data)
        conn.commit()
        conn.close()
        return redirect("/view")
    return render_template("add_stock.html")

# View stock
@app.route("/view")
def view_stock():
    if not session.get('admin'):
        return redirect("/")
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("SELECT * FROM stocks")
    stocks = c.fetchall()
    conn.close()
    return render_template("view_stocks.html", stocks=stocks)

# Delete stock
@app.route("/delete/<int:id>")
def delete_stock(id):
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("DELETE FROM stocks WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect("/view")

# Update stock
@app.route("/update/<int:id>", methods=["GET", "POST"])
def update_stock(id):
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    if request.method == "POST":
        data = (
            request.form['name'],
            request.form['image'],
            int(request.form['quantity']),
            float(request.form['price']),
            request.form['product_id'],
            request.form['expiry'],
            id
        )
        c.execute("""UPDATE stocks SET name=?, image=?, quantity=?, price=?, product_id=?, expiry=? WHERE id=?""", data)
        conn.commit()
        conn.close()
        return redirect("/view")
    else:
        c.execute("SELECT * FROM stocks WHERE id=?", (id,))
        stock = c.fetchone()
        conn.close()
        return render_template("add_stock.html", stock=stock, update=True)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data = (
            request.form['name'],
            int(request.form['age']),
            request.form['mobile'],
            request.form['dob'],
            request.form['location'],
            request.form['email'],
            request.form['password']
        )
        conn = sqlite3.connect('stock.db')
        c = conn.cursor()
        c.execute("INSERT INTO users (name, age, mobile, dob, location, email, password) VALUES (?, ?, ?, ?, ?, ?, ?)", data)
        conn.commit()
        conn.close()
        return redirect("/user_login")
    return render_template("register.html")

# User Login
@app.route("/user_login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        name = request.form['name']  # renamed for clarity
        password = request.form['password']
        conn = sqlite3.connect('stock.db')
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE name=? AND password=?", (name, password))
        user = c.fetchone()
        conn.close()
        if user:
            session['user_id'] = user[0]
            return redirect("/user_dashboard")
        else:
            return render_template("user_login.html", error="Invalid credentials")
    return render_template("user_login.html")


# User Dashboard
@app.route("/user_dashboard")
def user_dashboard():
    if not session.get('user_id'):
        return redirect("/user_login")
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("SELECT * FROM stocks")
    stocks = c.fetchall()
    conn.close()
    return render_template("user_dashboard.html", stocks=stocks)

# User send request to supplier
@app.route("/send_request/<int:stock_id>", methods=["GET", "POST"])
def send_request(stock_id):
    if not session.get('user_id'):
        return redirect("/user_login")
    if request.method == "POST":
        data = (
            session['user_id'],
            stock_id,
            int(request.form['quantity']),
            request.form['supply_date'],
            "Pending"
        )
        conn = sqlite3.connect('stock.db')
        c = conn.cursor()
        c.execute("INSERT INTO requests (user_id, stock_id, quantity, supply_date, status) VALUES (?, ?, ?, ?, ?)", data)
        conn.commit()
        conn.close()
        return redirect("/user_dashboard")
    return render_template("send_request.html", stock_id=stock_id)

# Supplier Login
@app.route("/supplier_login", methods=["GET", "POST"])
def supplier_login():
    if request.method == "POST":
        if request.form['username'] == "supplier" and request.form['password'] == "123456":
            session['supplier'] = True
            return redirect("/supplier_dashboard")
        else:
            return render_template("supplier_login.html", error="Invalid credentials")
    return render_template("supplier_login.html")

# Supplier dashboard
@app.route("/supplier_dashboard")
def supplier_dashboard():
    if not session.get('supplier'):
        return redirect("/supplier")
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute('''SELECT r.id, u.name, s.name, r.quantity, r.supply_date, r.status, s.id FROM requests r
                 JOIN users u ON r.user_id = u.id
                 JOIN stocks s ON r.stock_id = s.id''')
    requests_data = c.fetchall()
    conn.close()
    return render_template("supplier_dashboard.html", requests=requests_data)

@app.route("/send_stock/<int:req_id>/<int:stock_id>/<int:qty>")
def send_stock(req_id, stock_id, qty):
    if not session.get('supplier'):
        return redirect("/supplier_login")
    
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()

    # Get user email and product name via JOIN with stocks
    c.execute('''
        SELECT users.email, users.name, stocks.name
        FROM requests
        JOIN users ON requests.user_id = users.id
        JOIN stocks ON requests.stock_id = stocks.id
        WHERE requests.id = ?
    ''', (req_id,))
    
    user_info = c.fetchone()
    
    if user_info:
        user_email, user_name, product_name = user_info

        # Send email
        try:
            msg = Message("Your Stock Request Has Been Sent",
                          sender="your_email@gmail.com",
                          recipients=[user_email])
            msg.body = f"""
Hi {user_name},

Your request for '{product_name}' has been fulfilled by the supplier.
Quantity sent: {qty}

Thank you for using our system!
            """
            mail.send(msg)
        except Exception as e:
            print("Email sending failed:", e)

    # Reduce stock quantity
    c.execute("UPDATE stocks SET quantity = quantity - ? WHERE id = ?", (qty, stock_id))
    
    # Update request status
    c.execute("UPDATE requests SET status = 'Sent' WHERE id = ?", (req_id,))
    
    conn.commit()
    conn.close()
    
    return redirect("/supplier_dashboard")

@app.route("/dashboard")
def dashboard():
    if not session.get('admin'):
        return redirect("/")

    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("SELECT * FROM stocks")
    stocks = c.fetchall()

    # Prepare data for chart
    c.execute("SELECT name, quantity FROM stocks")
    data = c.fetchall()
    names = [row[0] for row in data]
    quantities = [row[1] for row in data]

    conn.close()
    return render_template("dashboard.html", stocks=stocks, names=names, quantities=quantities)

@app.route("/view_users")
def view_users():
    if not session.get('admin'):
        return redirect("/")
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users")
    users = c.fetchall()
    conn.close()
    return render_template("view_users.html", users=users)

@app.route("/delete_user/<int:id>")
def delete_user(id):
    if not session.get('admin'):
        return redirect("/")
    conn = sqlite3.connect('stock.db')
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect("/view_users")

from flask import Flask, render_template, request, redirect, flash
import smtplib
from email.mime.text import MIMEText

# Set this to your admin email and email credentials
ADMIN_EMAIL = "pro56work@gmail.com"
SENDER_EMAIL = "daminmain@gmail.com"
SENDER_PASSWORD = "kpqtxqskedcykwjz"

@app.route("/query", methods=["GET", "POST"])
def query():
    if request.method == "POST":
        name = request.form["name"]
        location = request.form["location"]
        mobile = request.form["mobile"]
        message = request.form["query"]

        # Save to DB (optional)
        conn = sqlite3.connect('stock.db')
        c = conn.cursor()
        c.execute("INSERT INTO queries (name, location, mobile, query) VALUES (?, ?, ?, ?)",
                  (name, location, mobile, message))
        conn.commit()
        conn.close()

        # Send Email to Admin
        try:
            subject = "New Query Submitted"
            body = f'''
            A new query has been submitted:

            Name: {name}
            Location: {location}
            Mobile: {mobile}
            Query: {message}
            '''
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = SENDER_EMAIL
            msg["To"] = ADMIN_EMAIL

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.send_message(msg)

            flash("Query submitted successfully!", "success")
        except Exception as e:
            flash(f"Error sending email: {e}", "danger")

        return redirect("/query")

    return render_template("query.html")



if __name__ == "__main__":
    init_db()
    app.run(debug=True)