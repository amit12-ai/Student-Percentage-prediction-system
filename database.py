import mysql.connector
import pandas as pd
import hashlib
import streamlit as st
import re

# --- DATABASE CONNECTION ---
def get_connection():
    try:
        # First connect without database to ensure it exists
        temp_conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password=""
        )
        temp_cursor = temp_conn.cursor()
        temp_cursor.execute("CREATE DATABASE IF NOT EXISTS percentage_prediction")
        temp_conn.close()

        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="", 
            database="percentage_prediction"
        )
    except Exception as e:
        st.error(f"❌ Database Connection Error: {e}")
        return None

def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()

def is_valid_password(p):
    """
    Validation:
    - Min 6 chars
    - At least one number
    - At least one uppercase letter
    - At least one special character
    """
    if len(p) < 6: return False, "❌ Password must be at least 6 characters."
    if not re.search(r"[0-9]", p): return False, "❌ Password must contain a number."
    if not re.search(r"[A-Z]", p): return False, "❌ Password must contain an uppercase letter."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", p): return False, "❌ Password must contain a special character (@, #, etc.)."
    return True, ""

def validate_domain(email, domain):
    # Ensure domain starts with @ for consistent checking
    if not domain.startswith("@"):
        domain = "@" + domain
    if not email.lower().endswith(domain.lower()):
        return False, f"❌ Email must end with {domain}"
    return True, ""

# --- TABLE INITIALIZATION (Prevents app.py crash) ---
def create_user_table():
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255) UNIQUE, password VARCHAR(255), role VARCHAR(50))")
    conn.commit(); conn.close()

def create_submission_table():
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS submission (
        id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255), 
        hours_studied FLOAT, attendance FLOAT, previous_score FLOAT, 
        tutoring_sessions INT, parental_involvement INT, motivation_level INT, 
        teacher_quality INT, prediction FLOAT, timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit(); conn.close()

def create_settings_table():
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS settings (`key` VARCHAR(255) PRIMARY KEY, `value` VARCHAR(255))")
    cursor.execute("INSERT IGNORE INTO settings (`key`, `value`) VALUES ('teacher_signup_key', 'Admin@2026')")
    conn.commit(); conn.close()

def create_notes_table():
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INT AUTO_INCREMENT PRIMARY KEY, 
        teacher_name VARCHAR(255), 
        student_username VARCHAR(255), 
        note_content TEXT, 
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_resolved TINYINT DEFAULT 0,
        resolved_at TIMESTAMP NULL)""")
    
    # Migration: Add columns if they don't exist
    try:
        cursor.execute("ALTER TABLE notes ADD COLUMN is_resolved TINYINT DEFAULT 0")
    except: pass
    try:
        cursor.execute("ALTER TABLE notes ADD COLUMN resolved_at TIMESTAMP NULL")
    except: pass
    
    conn.commit(); conn.close()

def create_notifications_table():
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS notifications (
        id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255), role VARCHAR(50), 
        message TEXT, is_read BOOLEAN DEFAULT FALSE, timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit(); conn.close()

# --- USER MANAGEMENT ---
def delete_user(username):
    conn = get_connection(); cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE username=%s", (username,))
        conn.commit(); return True, "✅ User Deleted"
    except: return False, "❌ Error Deleting User"
    finally: conn.close()

def reset_user_password(username, new_password):
    conn = get_connection(); cursor = conn.cursor()
    try:
        cursor.execute("UPDATE users SET password=%s WHERE username=%s", (hash_password(new_password), username))
        conn.commit(); return True, "✅ Password Reset"
    except: return False, "❌ User Not Found"
    finally: conn.close()

def update_user_password(username, new_password):
    """Simple wrapper for updating password without error handling for reset flow."""
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("UPDATE users SET password=%s WHERE username=%s", (hash_password(new_password), username))
    conn.commit(); conn.close()
    return True

# --- AUTH & REGISTRATION ---
def authenticate_user(username, password):
    conn = get_connection()
    if not conn: return None
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, hash_password(password)))
    user = cursor.fetchone(); conn.close()
    return user

def register_student(u, p):
    # Validation
    v_dom, m_dom = validate_domain(u, "@student.com")
    if not v_dom: return False, m_dom
    v_pass, m_pass = is_valid_password(p)
    if not v_pass: return False, m_pass

    conn = get_connection()
    if not conn: return False, "❌ DB Connection Error"
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'student')", (u, hash_password(p)))
        conn.commit(); return True, "✅ Registered"
    except: return False, "❌ Email already exists"; 
    finally: conn.close()

def register_teacher(u, p, k):
    # Validation
    v_dom, m_dom = validate_domain(u, "@teacher.com")
    if not v_dom: return False, m_dom
    v_pass, m_pass = is_valid_password(p)
    if not v_pass: return False, m_pass

    if k != get_current_secret_key(): return False, "❌ Key Error"
    conn = get_connection()
    if not conn: return False, "❌ DB Connection Error"
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'teacher')", (u, hash_password(p)))
        conn.commit(); return True, "✅ Registered"
    except: return False, "❌ Email already exists"; 
    finally: conn.close()

def register_principal(u, p):
    if is_principal_registered(): return False, "❌ Principal already exists."
    
    # Domain Validation
    v_dom, m_dom = validate_domain(u, "@school.com")
    if not v_dom: return False, m_dom

    # Password Validation
    v_pass, m_pass = is_valid_password(p)
    if not v_pass: return False, m_pass

    conn = get_connection()
    if not conn: return False, "❌ DB Connection Error"
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'admin')", (u, hash_password(p)))
        conn.commit(); return True, "✅ Admin Registered"
    except: return False, "❌ Error"; 
    finally: conn.close()

def is_principal_registered():
    conn = get_connection()
    if not conn: return False
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'admin' LIMIT 1")
    res = cursor.fetchone(); conn.close()
    return res is not None

def get_principal_email():
    conn = get_connection()
    if not conn: return "admin@school.com"
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE role = 'admin' LIMIT 1")
    res = cursor.fetchone(); conn.close()
    return res[0] if res else "admin@school.com"

# --- DATA & SUBMISSIONS ---
def insert_submission(username, h, a, prev, t, p, m, q, pred):
    conn = get_connection(); cursor = conn.cursor()
    query = "INSERT INTO submission (username, hours_studied, attendance, previous_score, tutoring_sessions, parental_involvement, motivation_level, teacher_quality, prediction) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
    cursor.execute(query, (username, h, a, prev, t, p, m, q, pred))
    conn.commit(); conn.close()

def clear_all_submissions():
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("DELETE FROM submission")
    conn.commit(); conn.close()

def get_all_submissions():
    conn = get_connection()
    if not conn: return pd.DataFrame()
    df = pd.read_sql("SELECT * FROM submission ORDER BY timestamp DESC", conn)
    conn.close(); return df

def get_user_submissions(username):
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM submission WHERE username=%s ORDER BY timestamp DESC", conn, params=(username,))
    conn.close(); return df

def has_submitted_today(username):
    conn = get_connection()
    if not conn: return False
    cursor = conn.cursor()
    # Check if any submission exists for this user in the current calendar day
    query = "SELECT COUNT(*) FROM submission WHERE username = %s AND DATE(timestamp) = CURDATE()"
    cursor.execute(query, (username,))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

# --- NOTES & MESSAGES ---
def add_private_teacher_note(recipient, sender, note):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("INSERT INTO notes (teacher_name, student_username, note_content) VALUES (%s, %s, %s)", (sender, recipient, note))
    conn.commit(); conn.close()
    
    # Trigger notification (Format name: e.g. Hari)
    clean_sender = sender.split('@')[0].capitalize()
    
    if recipient.startswith("PRIVATE_TO_"):
        actual_recipient = recipient.replace("PRIVATE_TO_", "")
        principal_email = get_principal_email()
        
        # Determine role for notification
        if actual_recipient == principal_email:
            notif_role = 'admin'
            notification_msg = f"🤫 New private message from Teacher {clean_sender}."
        else:
            notif_role = 'teacher'
            notification_msg = f"🤫 New private message from Principal."
        add_notification(actual_recipient, notif_role, notification_msg)
    else:
        # Standard student note
        notification_msg = f"🔔 Your teacher {clean_sender} left a note for you."
        add_notification(recipient, 'student', notification_msg)

def get_student_notes(username):
    conn = get_connection()
    if not conn: return pd.DataFrame()
    df = pd.read_sql("SELECT * FROM notes WHERE student_username=%s", conn, params=(username,))
    conn.close(); return df

# THIS WAS THE MISSING FUNCTION CAUSING YOUR ERROR
def delete_teacher_note(student_username, timestamp):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notes WHERE student_username=%s AND timestamp=%s", (student_username, timestamp))
    conn.commit(); conn.close()

def mark_note_as_resolved(note_id):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("UPDATE notes SET is_resolved = 1, resolved_at = CURRENT_TIMESTAMP WHERE id=%s", (note_id,))
    conn.commit(); conn.close()

# --- NOTIFICATIONS ---
def add_notification(username, role, message):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("INSERT INTO notifications (username, role, message) VALUES (%s, %s, %s)", (username, role, message))
    conn.commit(); conn.close()

def get_unread_notifications(username, role):
    conn = get_connection()
    if not conn: return pd.DataFrame()
    df = pd.read_sql("SELECT * FROM notifications WHERE (username=%s OR role=%s) AND is_read=FALSE", conn, params=(username, role))
    conn.close(); return df

def mark_notifications_as_read(username, role):
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("UPDATE notifications SET is_read=TRUE WHERE username=%s OR role=%s", (username, role))
    conn.commit(); conn.close()

# --- SETTINGS ---
def get_current_secret_key():
    conn = get_connection(); cursor = conn.cursor()
    try:
        cursor.execute("SELECT value FROM settings WHERE `key`='teacher_signup_key'")
        res = cursor.fetchone(); return res[0] if res else "Admin@2026"
    except: return "Admin@2026"
    finally: conn.close()

def update_secret_key(new_key):
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("UPDATE settings SET value=%s WHERE `key`='teacher_signup_key'", (new_key,))
    conn.commit(); conn.close()