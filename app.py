from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    role = db.Column(db.String(20))  # admin, analyst, viewer
    status = db.Column(db.String(20))  # active/inactive


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float)
    type = db.Column(db.String(20))  # income/expense
    category = db.Column(db.String(50))
    date = db.Column(db.String(20))
    description = db.Column(db.String(200))
    user_id = db.Column(db.Integer)

# ---------------- ROLE CHECK ----------------

def check_permission(role, action):
    if role == "admin":
        return True
    if role == "analyst" and action in ["read", "summary"]:
        return True
    if role == "viewer" and action == "read":
        return True
    return False

# ---------------- USER APIs ----------------

@app.route('/users', methods=['POST'])
def create_user():
    data = request.json

    if not data.get('name') or not data.get('email') or not data.get('role'):
        return jsonify({"error": "Missing fields"}), 400

    user = User(
        name=data['name'],
        email=data['email'],
        role=data['role'],
        status='active'
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "User created"})


@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([{
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "status": u.status
    } for u in users])

# ---------------- TRANSACTION APIs ----------------

@app.route('/transactions', methods=['POST'])
def create_transaction():
    role = request.headers.get('role')

    if not check_permission(role, "create"):
        return jsonify({"error": "Access denied"}), 403

    data = request.json

    if not data.get('amount') or not data.get('type'):
        return jsonify({"error": "Invalid input"}), 400

    t = Transaction(
        amount=data['amount'],
        type=data['type'],
        category=data.get('category', ''),
        date=data.get('date', ''),
        description=data.get('description', ''),
        user_id=data.get('user_id')
    )
    db.session.add(t)
    db.session.commit()
    return jsonify({"message": "Transaction added"})


@app.route('/transactions', methods=['GET'])
def get_transactions():
    role = request.headers.get('role')

    if not check_permission(role, "read"):
        return jsonify({"error": "Access denied"}), 403

    type_filter = request.args.get('type')
    category_filter = request.args.get('category')

    query = Transaction.query

    if type_filter:
        query = query.filter_by(type=type_filter)
    if category_filter:
        query = query.filter_by(category=category_filter)

    transactions = query.all()

    return jsonify([{
        "id": t.id,
        "amount": t.amount,
        "type": t.type,
        "category": t.category,
        "date": t.date,
        "description": t.description
    } for t in transactions])

# ---------------- SUMMARY APIs ----------------

@app.route('/summary', methods=['GET'])
def summary():
    role = request.headers.get('role')

    if not check_permission(role, "summary"):
        return jsonify({"error": "Access denied"}), 403

    transactions = Transaction.query.all()

    income = sum(t.amount for t in transactions if t.type == "income")
    expense = sum(t.amount for t in transactions if t.type == "expense")

    return jsonify({
        "total_income": income,
        "total_expense": expense,
        "balance": income - expense
    })


@app.route('/summary/category', methods=['GET'])
def category_summary():
    role = request.headers.get('role')

    if not check_permission(role, "summary"):
        return jsonify({"error": "Access denied"}), 403

    data = {}
    transactions = Transaction.query.all()

    for t in transactions:
        data[t.category] = data.get(t.category, 0) + t.amount

    return jsonify(data)

# ---------------- RUN ----------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)