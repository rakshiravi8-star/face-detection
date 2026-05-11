from flask import current_app, g
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash


# Initialize MongoDB
def init_db(app):
    client = MongoClient(app.config['MONGO_URI'])
    app.mongo_client = client
    app.mongo_db = client[app.config['MONGO_DBNAME']]


# Get DB instance
def get_db():
    if 'mongo_db' not in g:
        g.mongo_db = current_app.mongo_db
    return g.mongo_db


# Create new user
def create_user(username, email, password):
    db = get_db()
    users = db.users

    # Check if email already exists
    if users.find_one({'email': email}):
        return False

    users.insert_one({
        'username': username,
        'email': email,
        'password': generate_password_hash(password)
    })

    return True


# Authenticate user
def authenticate_user(email, password):
    db = get_db()
    users = db.users

    user = users.find_one({'email': email})

    if user and check_password_hash(user['password'], password):
        return user

    return None


# Optional: Log visitor (if you want to use from here instead of alert_system)
def log_visitor(name, status, image_path=None):
    db = get_db()
    visitors = db.visitors

    visitors.insert_one({
        'name': name,
        'status': status,
        'image_path': image_path,
    })