import streamlit as st
from database import (
    create_user_table,
    create_submission_table,
    create_settings_table,
    register_student,
    register_teacher,
    authenticate_user,
    create_notes_table,
    is_principal_registered,
    register_principal,
    create_notifications_table,
    get_unread_notifications,
    mark_notifications_as_read,
    add_private_teacher_note,
    get_student_notes,
    add_notification,
    mark_note_as_resolved,
    get_principal_email,
    hash_password,
    is_valid_password,
    update_user_password
)

# -------------------------------
# DATABASE INITIALIZATION
# -------------------------------
# This ensures tables exist before the app tries to query them
create_user_table()
create_submission_table()
create_settings_table()
create_notes_table()
create_notifications_table()

from prediction import prediction_page
from student_progress import studentperformance
from admin import admin_page
from prediction import LinearRegression

# -------------------------------
# CONFIG & STYLING
# -------------------------------
st.set_page_config(page_title="AI Performance Predictor", page_icon="📘", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    
    * { font-family: 'Inter', sans-serif; }

    /* Global App Styling - Deepened for better white text contrast */
    .stApp { 
        background: radial-gradient(circle at top left, #0f172a, #111827), 
                    linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
        background-attachment: fixed;
        color: #f8fafc; 
    }

    /* Glassmorphism Container */
    .glass-card { 
        background: rgba(15, 23, 42, 0.4); 
        backdrop-filter: blur(20px) saturate(180%); 
        border: 1px solid rgba(255, 255, 255, 0.1); 
        border-radius: 20px; 
        padding: 40px; 
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        margin-bottom: 25px;
    }

    /* Premium Buttons */
    .stButton > button { 
        background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%); 
        color: white !important; 
        border-radius: 12px; 
        border: none;
        padding: 12px 28px;
        font-weight: 600;
        letter-spacing: 0.5px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        width: 100%;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.2), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        background: linear-gradient(90deg, #60a5fa 0%, #3b82f6 100%);
    }

    /* Sidebar Customization */
    section[data-testid="stSidebar"] {
        background: rgba(15, 23, 42, 0.9) !important;
        backdrop-filter: blur(10px);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }

    /* Better Label Contrast */
    label, .stMarkdown p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* DRASTIC SELECTBOX & INPUT FIXES */
    /* Force containers to be dark and text to be white */
    .stTextInput input, .stNumberInput input, .stTextArea textarea, 
    div[data-baseweb="select"] > div,
    div[data-baseweb="base-input"] {
        background-color: #1e293b !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important;
        border-radius: 10px !important;
    }

    /* Target nested text in selectboxes and inputs */
    .stTextInput input, .stSelectbox div[data-baseweb="select"] *, 
    .stNumberInput input, .stTextArea textarea,
    div[data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
        text-shadow: 0px 1px 2px rgba(0,0,0,0.5);
    }

    /* Dropdown menu item visibility (When clicking the selectbox) */
    div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li {
        background-color: #ffffff !important;
        color: #1e293b !important;
        font-weight: 500 !important;
    }

    /* Streamlit Tabs Contrast */
    button[data-baseweb="tab"] div p {
        color: #e2e8f0 !important;
        font-weight: 600 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] div p {
        color: #ffffff !important;
        font-size: 1.1rem !important;
        border-bottom: 2px solid #3b82f6;
    }

    /* Metric Visibility */
    [data-testid="stMetricLabel"] {
        color: #cbd5e1 !important;
        font-weight: 600 !important;
        text-transform: uppercase;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* Alert High-Contrast Styling */
    .stAlert {
        background: rgba(30, 41, 59, 0.9) !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important;
        color: #ffffff !important;
        border-radius: 12px !important;
    }

    .stAlert [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* Sidebar Fixes */
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
    }

    /* Help text/Caption contrast */
    .stCaption { 
        color: #cbd5e1 !important; 
        font-weight: 500 !important;
    }

    h1, h2, h3 { color: #ffffff !important; font-weight: 700 !important; }

    /* Custom Tip Cards for Recommendations */
    .tip-container {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 20px;
    }

    .tip-card {
        background: rgba(255, 255, 255, 0.95);
        color: #1e293b !important;
        padding: 18px;
        border-radius: 12px;
        border-left: 6px solid #3b82f6;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        font-size: 1.1rem;
        font-weight: 500;
        line-height: 1.5;
        transition: transform 0.2s ease;
    }
    
    .tip-card:hover {
        transform: translateX(5px);
    }

    div[data-testid="stMarkdownContainer"] .tip-card p {
        color: #1e293b !important;
        margin: 0 !important;
        text-shadow: none !important;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------
# SIGNUP & LOGIN FUNCTIONS
# -------------------------------

def principal_signup_page():
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.title("🛡️ Principal Registration")
    if is_principal_registered():
        st.error("The Principal account is already registered.")
        if st.button("Proceed to Login"):
            st.session_state.signup_success = False
            st.rerun()
    else:
        username = st.text_input("Admin Email", placeholder="admin@school.com", key="p_email")
        st.caption("Password: Min 6 chars, 1 Upper, 1 Number, 1 Special.")
        password = st.text_input("Password", type="password", key="p_pass")
        if st.button("Create Admin Account"):
            if username and password:
                success, msg = register_principal(username, password)
                if success:
                    st.success(msg)
                    st.balloons()
                    st.button("Login Now ➔", on_click=lambda: st.session_state.update({"nav_selection": "Login"}))
                else: st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)

def student_signup():
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.title("🎓 Student Signup")
    u = st.text_input("Email", placeholder="amit@student.com", key="s_email")
    st.caption("Password: Min 6 chars, 1 Upper, 1 Number, 1 Special.")
    p = st.text_input("Password", type="password", key="s_pass")
    if st.button("Register"):
        if u and p:
            success, msg = register_student(u, p)
            if success:
                st.success(f"{msg}! Please login to continue.")
                st.balloons()
                # Notification for admin
                display_name = u.split('@')[0].capitalize()
                notif_msg = f"🎓 New student enrolled: {display_name} ({u})"
                add_notification('admin', 'admin', notif_msg)
                
                if st.button("Go to Login"):
                    st.session_state.nav_selection = "Login"
                    st.rerun()
            else: st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)

def teacher_signup():
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.title("👨‍🏫 Teacher Signup")
    u = st.text_input("Email", placeholder="teacher@teacher.com", key="t_email")
    st.caption("Password: Min 6 chars, 1 Upper, 1 Number, 1 Special.")
    p = st.text_input("Password", type="password", key="t_pass")
    k = st.text_input("Secret Key", type="password")
    if st.button("Register Teacher"):
        if u and p and k:
            success, msg = register_teacher(u, p, k)
            if success:
                st.success(f"{msg}! Teacher account created.")
                st.balloons()
                if st.button("Login Now"):
                    st.session_state.nav_selection = "Login"
                    st.rerun()
            else: st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)

def login_page():
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.title("🔐 Secure Login")
    username = st.text_input("Email")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        user = authenticate_user(username, password)
        if user:
            st.session_state.logged_in = True
            st.session_state.username = user['username'] if isinstance(user, dict) else user[1]
            st.session_state.role = user['role'] if isinstance(user, dict) else user[2]
            
            # CHECK FOR DEFAULT PASSWORD (Student@2026)
            if st.session_state.role == "student" and hash_password(password) == hash_password("Student@2026"):
                st.session_state.force_password_change = True
            else:
                st.session_state.force_password_change = False
            st.rerun()
        else:
            st.error("Invalid credentials.")
    
    st.info("🎓 **Student Access**: Please login with the credentials provided by your school administration.")
    st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------
# MAIN ROUTING
# -------------------------------
if "nav_selection" not in st.session_state:
    st.session_state.nav_selection = "Login"

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.sidebar.title("📘 Navigation")
    menu = ["Login", "Teacher Signup"]
    if not is_principal_registered():
        menu.append("Principal Signup")
    
    # Check if nav_selection is in the current menu (e.g. if Principal Signup was removed)
    if st.session_state.nav_selection not in menu:
        st.session_state.nav_selection = "Login"
        
    page = st.sidebar.selectbox("Go to:", menu, key="nav_selection")

    if page == "Login": login_page()
    elif page == "Teacher Signup": teacher_signup()
    elif page == "Principal Signup": principal_signup_page()

else:
    # --- LOGGED IN USER INTERFACE ---
    display_name = st.session_state.username.split("@")[0].capitalize()
    st.sidebar.success(f"Welcome, **{display_name}**!")

    # --- FORCE PASSWORD CHANGE SCREEN ---
    if st.session_state.get("force_password_change", False):
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.header("🔒 Change Your Password")
        st.info("Your account was created with a temporary password (Student@2026). Please set a new private password to continue.")
        
        new_p = st.text_input("New Password", type="password")
        conf_p = st.text_input("Confirm Password", type="password")
        
        if st.button("Save New Password"):
            if new_p == conf_p:
                is_valid, msg = is_valid_password(new_p)
                if is_valid:
                    if new_p == "Student@2026":
                        st.error("❌ New password cannot be the same as the temporary password.")
                    else:
                        update_user_password(st.session_state.username, new_p)
                        st.session_state.force_password_change = False
                        st.success("✅ Password updated successfully! Redirecting...")
                        st.balloons()
                        st.rerun()
                else:
                    st.error(msg)
            else:
                st.error("❌ Passwords do not match.")
        st.markdown("</div>", unsafe_allow_html=True)

    # Notifications handling
    elif st.session_state.role: # Only show normal UI if not forced to change password
        # Notifications handling
        unread_df = get_unread_notifications(st.session_state.username, st.session_state.role)
        if not unread_df.empty:
            with st.sidebar.expander(f"🔔 Notifications ({len(unread_df)})", expanded=True):
                for idx, row in unread_df.iterrows():
                    st.info(row['message'])
                if st.button("Clear All"):
                    mark_notifications_as_read(st.session_state.username, st.session_state.role)
                    st.rerun()

        # 1. PRINCIPAL ROUTING (Checks both Role and Email suffix for security)
        if st.session_state.role == "admin" or st.session_state.username.endswith("@school.com"):
            st.sidebar.markdown("---")
            admin_nav = st.sidebar.radio("Principal Dashboard", ["⚙️ System Control", "📊 Student Analysis"])
            if admin_nav == "⚙️ System Control":
                admin_page()
            else:
                studentperformance()

        # 2. TEACHER ROUTING
        elif st.session_state.role == "teacher":
            studentperformance()

        # 3. STUDENT ROUTING
        else:
            prediction_page()

    # LOGOUT
    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.role = ""
        st.rerun()

st.markdown("<br><center>© 2026 Percentage Prediction System</center>", unsafe_allow_html=True)