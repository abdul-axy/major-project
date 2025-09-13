from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Database Config
db_config = {
    'host': 'localhost',
    'user': 'root',       # change if different
    'password': 'root',   # change if different
    'database': 'expenditure_tracker'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

# ---------- ROUTES ----------
@app.route('/')
def home():
    return redirect(url_for('signup'))

# SIGNUP
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']  # plain text

        try:
            conn = get_db_connection()
            if conn:
                print("connected")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                           (name, email, password))
            conn.commit()
            cursor.close()
            conn.close()
            flash("Account created successfully! Please login.", "success")
            return redirect(url_for('login'))
        except Error as e:
            flash("Error: " + str(e), "danger")

    return render_template('signup.html')

# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password_input = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and user['password'] == password_input:  # plain text match
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password", "danger")

    return render_template('login.html')

# DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    user_name = session['user_name']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # total expenses
    cursor.execute("SELECT IFNULL(SUM(amount),0) as total FROM expenses WHERE user_id=%s", (user_id,))
    total_expenses = cursor.fetchone()['total']

    # this month expenses
    cursor.execute("SELECT IFNULL(SUM(amount),0) as monthly FROM expenses WHERE user_id=%s AND MONTH(date)=MONTH(CURDATE())", (user_id,))
    monthly_expenses = cursor.fetchone()['monthly']

    # recent 5 expenses
    cursor.execute("SELECT * FROM expenses WHERE user_id=%s ORDER BY date DESC LIMIT 5", (user_id,))
    recent_expenses = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('dashboard.html',
                           user_name=user_name,
                           total_expenses=total_expenses,
                           monthly_expenses=monthly_expenses,
                           remaining_budget=0,  # later we’ll add budgets
                           recent_expenses=recent_expenses)

# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ADD EXPENSE
@app.route('/add-expense', methods=['POST'])
def add_expense():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    amount = request.form['amount']
    category = request.form['category']
    date = request.form['date']
    note = request.form['note']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO expenses (user_id, amount, category, date, note) VALUES (%s, %s, %s, %s, %s)",
                   (user_id, amount, category, date, note))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('dashboard'))

if __name__ == "__main__":
    app.run(debug=True)
