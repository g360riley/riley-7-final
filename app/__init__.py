from flask import Flask, g
from flask_login import LoginManager, current_user
from .app_factory import create_app
from .db_connect import close_db, get_db
import os

app = create_app()
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.session_protection = 'strong'  # Enhanced session protection

@login_manager.user_loader
def load_user(user_id):
    from .models import User
    db = get_db()
    if db:
        return User.get_by_id(db, int(user_id))
    return None

# Register Blueprints
from app.blueprints.examples import examples
from app.blueprints.auth import auth
from app.blueprints.portfolio import portfolio
from app.blueprints.transactions import transactions

app.register_blueprint(examples, url_prefix='/example')
app.register_blueprint(auth, url_prefix='/auth')
app.register_blueprint(portfolio, url_prefix='/portfolio')
app.register_blueprint(transactions, url_prefix='/transactions')

from . import routes

@app.before_request
def before_request():
    g.db = get_db()
    if g.db is None:
        print("Warning: Database connection unavailable. Some features may not work.")

@app.after_request
def add_security_headers(response):
    """Add security headers to prevent caching of sensitive pages"""
    # If user is authenticated or this is a protected route, prevent caching
    if current_user.is_authenticated:
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

# Setup database connection teardown
@app.teardown_appcontext
def teardown_db(exception=None):
    close_db(exception)