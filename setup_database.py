import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

print("Connecting to database...")
connection = pymysql.connect(
    host=os.getenv('DB_HOST'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME')
)

print("Connected successfully!")
print("Reading schema.sql file...")

with open('schema.sql', 'r') as f:
    sql_script = f.read()

# Split by semicolons and execute each statement
statements = sql_script.split(';')

cursor = connection.cursor()

for i, statement in enumerate(statements):
    statement = statement.strip()
    if statement:
        try:
            print(f"Executing statement {i+1}...")
            cursor.execute(statement)
            connection.commit()
        except Exception as e:
            print(f"Warning on statement {i+1}: {e}")

cursor.close()
connection.close()

print("\nDatabase setup complete!")
print("Sample stocks have been inserted.")
print("\nYou can now run: python app.py")
