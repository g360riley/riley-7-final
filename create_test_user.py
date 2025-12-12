"""
Script to create a test user account for development
Username: testuser
Password: test123
Email: test@test.com
"""
from app import app
from app.db_connect import get_db
from app.models import User

def create_test_user():
    with app.app_context():
        db = get_db()

        if not db:
            print("Error: Could not connect to database")
            return

        try:
            # Check if test user already exists
            existing_user = User.get_by_username(db, 'testuser')
            if existing_user:
                print("Test user 'testuser' already exists!")
                print("Username: testuser")
                print("Password: test123")
                return

            # Create test user
            user = User.create(db, 'testuser', 'test@test.com', 'test123')
            print("Test user created successfully!")
            print("Username: testuser")
            print("Password: test123")
            print("Email: test@test.com")
            print(f"User ID: {user.user_id}")

        except Exception as e:
            print(f"Error creating test user: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    create_test_user()
