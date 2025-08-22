from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import hashlib
import mysql.connector
import os
import re # Import regex module
from datetime import datetime # Import datetime for timestamp
import pytz # Import pytz for timezone handling
import secrets # For generating secure random passwords
import string # For string constants

# Initialize Flask app and enable CORS
app = Flask(__name__)
CORS(app)

# --- MySQL Database Connection Configuration ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'mysql', # Your MySQL root password
    'database': 'smart_education_db'
}

# Function to get a new database connection and cursor
def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL: {err}")
        return None

# Define IST timezone
IST = pytz.timezone('Asia/Kolkata')

# --- Pandas DataFrame for Aggregated Dropout Data (CSV-based) ---
CSV_FILE_PATH = 'RS_Session_256_AU_808_1.csv' # Updated filename
df_dropout_data = pd.DataFrame() # Initialize empty DataFrame

try:
    if os.path.exists(CSV_FILE_PATH):
        df_dropout_data = pd.read_csv(CSV_FILE_PATH)
        print(f"Successfully loaded {CSV_FILE_PATH}")
        
        # Robust column cleaning: replace non-alphanumeric/underscore with underscore,
        # then replace multiple underscores with single, and strip leading/trailing underscores
        def clean_col_name(col_name):
            col_name = re.sub(r'[^a-zA-Z0-9_]', '_', col_name.strip())
            col_name = re.sub(r'_{2,}', '_', col_name)
            return col_name.strip('_')

        df_dropout_data.columns = [clean_col_name(col) for col in df_dropout_data.columns]
        
        # Convert relevant columns to numeric, coercing errors to NaN
        for col in df_dropout_data.columns:
            if col not in ['Year_wise', 'State_UT']:
                df_dropout_data[col] = pd.to_numeric(df_dropout_data[col], errors='coerce')
        
        # Fill any NaN values that resulted from coercion with 0 or a suitable default
        df_dropout_data = df_dropout_data.fillna(0)
        
        print("Columns after cleaning:", df_dropout_data.columns.tolist())

    else:
        print(f"Error: {CSV_FILE_PATH} not found. Analytics data will be empty.")
except Exception as e:
    print(f"Error loading aggregated CSV file: {e}")
    print("Analytics data will be empty.")


# Helper function to hash passwords
def hash_password(password):
    """Hashes a password using SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()

# Function to generate a random password
def generate_random_password(length=12):
    characters = string.ascii_letters + string.digits + string.punctuation
    password = ''.join(secrets.choice(characters) for i in range(length))
    return password

# Placeholder for email sending
def send_email(to_email, subject, body):
    """
    Placeholder function for sending emails.
    In a real application, integrate with an SMTP server or email service (e.g., SendGrid, Mailgun).
    """
    print(f"\n--- SIMULATING EMAIL SEND ---")
    print(f"To: {to_email}")
    print(f"Subject: {subject}")
    print(f"Body: {body}")
    print(f"-----------------------------\n")
    # Example using smtplib (requires configuration):
    # import smtplib
    # from email.mime.text import MIMEText
    # msg = MIMEText(body)
    # msg['Subject'] = subject
    # msg['From'] = "your_email@example.com" # Configure your sender email
    # msg['To'] = to_email
    # with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp: # Example for Gmail
    #     smtp.login('your_email@example.com', 'your_email_password') # Use app-specific passwords for security
    #     smtp.send_message(msg)


# API endpoint for user signup (uses MySQL)
@app.route('/api/signup', methods=['POST'])
def signup():
    """Handles new user registration in MySQL database."""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    name = data.get('name') # New: Get name
    email = data.get('email') # New: Get email

    if not all([username, password, name, email]): # New: Validate all fields
        return jsonify({"status": "fail", "message": "Username, password, name, and email are required"}), 400

    hashed_password = hash_password(password)
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        
        # Check if username or email already exists
        cursor.execute("SELECT * FROM users WHERE username = %s OR email = %s", (username, email))
        if cursor.fetchone():
            return jsonify({"status": "fail", "message": "Username or Email already exists"}), 409

        query = "INSERT INTO users (username, password, name, email, role) VALUES (%s, %s, %s, %s, 'user')" # New: Insert name and email
        cursor.execute(query, (username, hashed_password, name, email))
        conn.commit()
        return jsonify({"status": "success", "message": "User registered successfully!"}), 201
    except mysql.connector.Error as err:
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# API endpoint for user login (uses MySQL)
@app.route('/api/login', methods=['POST'])
def login():
    """Authenticates user against MySQL database and returns their role and a redirect URL."""
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"status": "fail", "message": "Username and password are required"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)

        # Get current time in IST
        current_ist_time = datetime.now(IST)

        if username == 'Admin' and password == 'Admin@123':
            # Update last_login for Admin
            try:
                cursor.execute("UPDATE users SET last_login = %s WHERE username = 'Admin'", (current_ist_time,))
                conn.commit()
            except mysql.connector.Error as err:
                print(f"Error updating Admin last_login: {err.msg}")
            return jsonify({"status": "success", "role": "admin", "redirect": "admin.html"})

        hashed_password = hash_password(password)
        query = "SELECT id, role FROM users WHERE username=%s AND password=%s"
        cursor.execute(query, (username, hashed_password))
        user = cursor.fetchone()
        
        if user:
            # Update last_login for regular user
            try:
                cursor.execute("UPDATE users SET last_login = %s WHERE id = %s", (current_ist_time, user['id']))
                conn.commit()
            except mysql.connector.Error as err:
                print(f"Error updating user last_login: {err.msg}")

            role = user['role']
            redirect_url = "admin.html" if role == 'admin' else "user.html"
            return jsonify({"status": "success", "role": role, "redirect": redirect_url})
        else:
            return jsonify({"status": "fail", "message": "Invalid credentials"}), 401
    except mysql.connector.Error as err:
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# API endpoint to fetch dropout analytics (uses Aggregated DataFrame)
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """
    Fetches and returns dropout data grouped by a specific filter from the aggregated DataFrame.
    Filters are based on the columns available in the provided CSV.
    """
    filter_by = request.args.get('filter')
    value_col = request.args.get('value_col', 'Secondary_9_10_Total') # Default to secondary total dropout

    # These are the expected cleaned column names from the CSV header
    expected_cleaned_cols = [
        'Year_wise', 'State_UT',
        'Primary_1_to_5_Girls', 'Primary_1_to_5_Boys', 'Primary_1_to_5_Total',
        'Upper_Primary_6_8_Girls', 'Upper_Primary_6_8_Boys', 'Upper_Primary_6_8_Total',
        'Secondary_9_10_Girls', 'Secondary_9_10_Boys', 'Secondary_9_10_Total'
    ]

    if filter_by not in expected_cleaned_cols or value_col not in expected_cleaned_cols:
        return jsonify({"status": "fail", "message": "Invalid filter or value column"}), 400

    if df_dropout_data.empty:
        return jsonify([])

    try:
        # Group by the selected filter_by column and sum the value_col
        df_grouped = df_dropout_data.groupby(filter_by)[value_col].sum().reset_index(name='count')
        df_grouped.rename(columns={filter_by: 'label'}, inplace=True)

        # Sort by label if it's numerical (like Year_wise)
        if pd.api.types.is_numeric_dtype(df_grouped['label']):
            df_grouped = df_grouped.sort_values(by='label', ascending=True)

        return jsonify(df_grouped.to_dict('records'))
    except Exception as e:
        return jsonify({"status": "fail", "message": f"Error processing analytics: {e}"}), 500

# API endpoint for submitting feedback (uses MySQL)
@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    data = request.json
    name = data.get('name')
    phone_number = data.get('phone_number')
    email = data.get('email')
    address = data.get('address')
    feedback_text = data.get('feedback_text')

    if not all([name, email, feedback_text]):
        return jsonify({"status": "fail", "message": "Name, Email, and Feedback are required."}), 400
    
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        query = """INSERT INTO feedback (name, phone_number, email, address, feedback_text, timestamp)
                   VALUES (%s, %s, %s, %s, %s, %s)"""
        cursor.execute(query, (name, phone_number, email, address, feedback_text, datetime.now(IST)))
        conn.commit()
        return jsonify({"status": "success", "message": "Feedback submitted successfully!"}), 201
    except mysql.connector.Error as err:
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# API endpoint for getting all feedback (uses MySQL)
@app.route('/api/feedback', methods=['GET'])
def get_all_feedback():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, name, phone_number, email, address, feedback_text, timestamp FROM feedback ORDER BY timestamp DESC")
        feedback_records = cursor.fetchall()
        return jsonify(feedback_records)
    except mysql.connector.Error as err:
        print(f"MySQL Error in get_all_feedback: {err}")
        return jsonify({"status": "fail", "message": f"Database error fetching feedback: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# API endpoint for deleting feedback (uses MySQL)
@app.route('/api/feedback/<int:feedback_id>', methods=['DELETE'])
def delete_feedback(feedback_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        cursor.execute("DELETE FROM feedback WHERE id = %s", (feedback_id,))
        conn.commit()
        if cursor.rowcount > 0:
            return jsonify({"status": "success", "message": "Feedback ignored and deleted."}), 200
        else:
            return jsonify({"status": "fail", "message": "Feedback not found."}), 404
    except mysql.connector.Error as err:
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# API endpoint for getting all users (uses MySQL)
@app.route('/api/users', methods=['GET'])
def get_all_users():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        # Fetch username, name, email, role, and last_login. DO NOT fetch password.
        cursor.execute("SELECT id, username, name, email, role, last_login FROM users ORDER BY username ASC") # New: Select name and email
        user_records = cursor.fetchall()
        return jsonify(user_records)
    except mysql.connector.Error as err:
        print(f"MySQL Error in get_all_users: {err}")
        return jsonify({"status": "fail", "message": f"Database error fetching users: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for deleting a user (uses MySQL)
@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        conn.commit()
        if cursor.rowcount > 0:
            return jsonify({"status": "success", "message": "User deleted successfully."}), 200
        else:
            return jsonify({"status": "fail", "message": "User not found."}), 404
    except mysql.connector.Error as err:
        print(f"MySQL Error in delete_user: {err}")
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for changing a user's password (uses MySQL)
@app.route('/api/users/<int:user_id>/change_password', methods=['PUT'])
def change_user_password(user_id):
    data = request.json
    new_password = data.get('new_password')

    if not new_password:
        return jsonify({"status": "fail", "message": "New password is required."}), 400

    hashed_new_password = hash_password(new_password)
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET password = %s WHERE id = %s", (hashed_new_password, user_id))
        conn.commit()
        if cursor.rowcount > 0:
            return jsonify({"status": "success", "message": "Password changed successfully."}), 200
        else:
            return jsonify({"status": "fail", "message": "User not found."}), 404
    except mysql.connector.Error as err:
        print(f"MySQL Error in change_user_password: {err}")
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for submitting a support request (password reset)
@app.route('/api/support_request', methods=['POST'])
def submit_support_request():
    data = request.json
    name = data.get('name')
    username = data.get('username')
    email = data.get('email')

    if not all([name, username, email]):
        return jsonify({"status": "fail", "message": "Name, Username, and Email are required."}), 400
    
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)

        # Check if the user exists in the users table
        cursor.execute("SELECT id FROM users WHERE username = %s AND email = %s", (username, email))
        user_exists = cursor.fetchone()
        if not user_exists:
            return jsonify({"status": "fail", "message": "User with provided username and email not found."}), 404

        query = """INSERT INTO support_requests (name, username, email, request_type, timestamp)
                   VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(query, (name, username, email, 'password_reset', datetime.now(IST)))
        conn.commit()
        return jsonify({"status": "success", "message": "Password reset request submitted. Check your email for instructions."}), 201
    except mysql.connector.Error as err:
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for getting all support requests (for admin)
@app.route('/api/support_requests', methods=['GET'])
def get_all_support_requests():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, name, username, email, request_type, status, timestamp FROM support_requests ORDER BY timestamp DESC")
        requests = cursor.fetchall()
        return jsonify(requests)
    except mysql.connector.Error as err:
        print(f"MySQL Error in get_all_support_requests: {err}")
        return jsonify({"status": "fail", "message": f"Database error fetching support requests: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for admin to trigger password reset for a user from support request
@app.route('/api/support_requests/<int:request_id>/reset_password', methods=['POST'])
def admin_reset_password_from_request(request_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor(dictionary=True)

        # Get the support request details
        cursor.execute("SELECT username, email FROM support_requests WHERE id = %s", (request_id,))
        support_request = cursor.fetchone()
        if not support_request:
            return jsonify({"status": "fail", "message": "Support request not found."}), 404
        
        username_to_reset = support_request['username']
        email_to_send_to = support_request['email']

        # Generate new password
        new_password = generate_random_password()
        hashed_new_password = hash_password(new_password)

        # Update user's password in the users table
        cursor.execute("UPDATE users SET password = %s WHERE username = %s", (hashed_new_password, username_to_reset))
        conn.commit()

        if cursor.rowcount > 0:
            # Mark support request as resolved
            cursor.execute("UPDATE support_requests SET status = 'resolved' WHERE id = %s", (request_id,))
            conn.commit()

            # Simulate sending email with new password
            subject = "Your Password Has Been Reset"
            body = f"Dear {username_to_reset},\n\nYour password has been reset. Your new temporary password is: {new_password}\n\nPlease log in and change your password immediately.\n\nRegards,\nSmart Education Team"
            send_email(email_to_send_to, subject, body) # Placeholder call

            return jsonify({"status": "success", "message": f"Password for {username_to_reset} reset and email simulated."}), 200
        else:
            return jsonify({"status": "fail", "message": "User not found in user accounts to reset password."}), 404
    except mysql.connector.Error as err:
        print(f"MySQL Error in admin_reset_password_from_request: {err}")
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# NEW API endpoint for admin to mark support request as responded/deleted
@app.route('/api/support_requests/<int:request_id>/respond', methods=['DELETE'])
def admin_respond_to_support_request(request_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "fail", "message": "Database connection failed."}), 500
        cursor = conn.cursor()
        cursor.execute("DELETE FROM support_requests WHERE id = %s", (request_id,))
        conn.commit()
        if cursor.rowcount > 0:
            return jsonify({"status": "success", "message": "Support request marked as responded and deleted."}), 200
        else:
            return jsonify({"status": "fail", "message": "Support request not found."}), 404
    except mysql.connector.Error as err:
        print(f"MySQL Error in admin_respond_to_support_request: {err}")
        return jsonify({"status": "fail", "message": f"Database error: {err.msg}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Student Data Management Endpoints (REMOVED/DISABLED) ---
# These endpoints are no longer compatible with the aggregated CSV data.
# They are kept as placeholders but will return an error.

@app.route('/api/students', methods=['GET', 'POST'])
@app.route('/api/students/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def student_management_disabled(id=None):
    return jsonify({"status": "fail", "message": "Student-level data management is not available with the current aggregated dataset."}), 405


if __name__ == '__main__':
    app.run(debug=True, port=5000)
