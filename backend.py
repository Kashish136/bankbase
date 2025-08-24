from flask import Flask, request, jsonify
from flask_mysqldb import MySQL
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import datetime
from functools import wraps

# --------- Flask App ---------
app = Flask(__name__)
CORS(app) 

# --------- MySQL Config ---------
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'KASH@ris7982'
app.config['MYSQL_DB'] = 'bankbase'  # Database name from SQL file
app.config['SECRET_KEY'] = 'supersecretkey'  # JWT secret

mysql = MySQL(app)

# --------- JWT Token Decorator ---------
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'x-access-token' in request.headers:
            token = request.headers['x-access-token']
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            cursor = mysql.connection.cursor()
            cursor.execute("SELECT * FROM users WHERE id = %s", (data['user_id'],))
            current_user = cursor.fetchone()
        except:
            return jsonify({'message': 'Token is invalid!'}), 401
        return f(current_user, *args, **kwargs)
    return decorated

# --------- Routes ---------

# Register new user
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    email = data['email']
    password = generate_password_hash(data['password'])
    
    cursor = mysql.connection.cursor()
    cursor.execute("INSERT INTO users (email, password) VALUES (%s,%s)", (email, password))
    mysql.connection.commit()
    cursor.close()
    
    # Create default account
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
    user_id = cursor.fetchone()[0]
    cursor.execute("INSERT INTO accounts (user_id, balance) VALUES (%s, %s)", (user_id, 0))
    mysql.connection.commit()
    cursor.close()
    
    return jsonify({'message':'User registered successfully!'})

# Login user
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data['email']
    password = data['password']
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    cursor.close()
    
    if not user or not check_password_hash(user[2], password):
        return jsonify({'message':'Invalid credentials!'}), 401
    
    token = jwt.encode({'user_id': user[0], 'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=1)},
                       app.config['SECRET_KEY'], algorithm="HS256")
    
    return jsonify({'token': token})

# Deposit money
@app.route('/deposit', methods=['POST'])
@token_required
def deposit(current_user):
    data = request.json
    amount = float(data['amount'])
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id, balance FROM accounts WHERE user_id=%s", (current_user[0],))
    account = cursor.fetchone()
    new_balance = account[1] + amount
    
    cursor.execute("UPDATE accounts SET balance=%s WHERE id=%s", (new_balance, account[0]))
    cursor.execute("INSERT INTO transactions (account_id, type, amount, balance_after) VALUES (%s,%s,%s,%s)",
                   (account[0], 'deposit', amount, new_balance))
    mysql.connection.commit()
    cursor.close()
    
    return jsonify({'message':'Deposit successful', 'new_balance': new_balance})

# Withdraw money
@app.route('/withdraw', methods=['POST'])
@token_required
def withdraw(current_user):
    data = request.json
    amount = float(data['amount'])
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id, balance FROM accounts WHERE user_id=%s", (current_user[0],))
    account = cursor.fetchone()
    
    if amount > account[1]:
        cursor.close()
        return jsonify({'message':'Insufficient balance!'}), 400
    
    new_balance = account[1] - amount
    cursor.execute("UPDATE accounts SET balance=%s WHERE id=%s", (new_balance, account[0]))
    cursor.execute("INSERT INTO transactions (account_id, type, amount, balance_after) VALUES (%s,%s,%s,%s)",
                   (account[0], 'withdraw', amount, new_balance))
    mysql.connection.commit()
    cursor.close()
    
    return jsonify({'message':'Withdrawal successful', 'new_balance': new_balance})

# Get account statement
@app.route('/statement', methods=['GET'])
@token_required
def statement(current_user):
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT t.id, t.type, t.amount, t.balance_after, t.created_at
        FROM transactions t
        JOIN accounts a ON t.account_id = a.id
        WHERE a.user_id=%s
        ORDER BY t.created_at ASC
    """, (current_user[0],))
    
    transactions = cursor.fetchall()
    cursor.close()
    
    result = []
    for t in transactions:
        result.append({
            'id': t[0],
            'type': t[1],
            'amount': t[2],
            'balance_after': t[3],
            'created_at': str(t[4])
        })
    
    return jsonify({'transactions': result})

# Fetch all accounts with total balance
@app.route('/accounts_summary', methods=['GET'])
def accounts_summary():
    cur = mysql.connection.cursor()
    
    # Fetch all accounts
    cur.execute("""
        SELECT a.id, u.email, a.balance
        FROM accounts a
        JOIN users u ON a.user_id = u.id
    """)
    accounts = cur.fetchall()
    
    # Fetch total balance
    cur.execute("SELECT SUM(balance) FROM accounts")
    total_balance = cur.fetchone()[0]
    
    cur.close()
    
    # Convert to list of dicts
    account_list = []
    for acc in accounts:
        account_list.append({
            "account_id": acc[0],
            "email": acc[1],
            "balance": float(acc[2])
        })
    
    return jsonify({
        "accounts": account_list,
        "total_balance": float(total_balance)
    })


# --------- Run App ---------
if __name__ == '__main__':
    app.run(debug=True)
