import streamlit as st
import numpy as np
import joblib
import pandas as pd
from database import (
    insert_submission, 
    get_user_submissions, 
    get_student_notes, 
    add_notification, 
    mark_note_as_resolved,
    has_submitted_today
)

# --- MODEL CLASS LOADER ---
# (Ensures your custom LinearRegression model loads without errors)
class LinearRegression:
    def __init__(self, learning_rate=0.0001, n_iters=5000):
        self.weights = None
        self.bias = None
    def predict(self, X):
        return np.dot(X, self.weights) + self.bias

def prediction_page():
    # --- STEP 0: LOGIN GUARD ---
    if not st.session_state.get("logged_in", False):
        st.error("🚨 Access Denied. Please login to use the prediction system.")
        return

    username = st.session_state.username
    display_name = username.split("@")[0].capitalize()

    # ---------------------------------------------------------
    # STEP 1: INITIALIZE STATE MANAGEMENT
    # ---------------------------------------------------------
    if "show_report" not in st.session_state:
        st.session_state.show_report = False
    if "last_prediction" not in st.session_state:
        st.session_state.last_prediction = None
    if "last_report" not in st.session_state:
        st.session_state.last_report = ""
    if "last_status" not in st.session_state:
        st.session_state.last_status = ("PASSING", "#43cea2")
    
    # Tracker for your specific 7 inputs
    if "last_inputs" not in st.session_state:
        st.session_state.last_inputs = (5, 0, 0, 0, 1, 1, 1)

    # Callback to reset inputs to your specific ranges
    def reset_inputs_callback():
        st.session_state.h_studied_in = 5.0    # Min Study Hours
        st.session_state.attendance_in = 80.0 # Default Attendance
        st.session_state.prev_score_in = 50.0  # Default Previous Score
        st.session_state.tutoring_in = "Medium"
        st.session_state.parental_in = "Medium"
        st.session_state.motivation_in = "Medium"
        st.session_state.quality_in = "Medium"
        
        st.session_state.last_inputs = (5.0, 80.0, 1, 50.0, 1, 1, 1)
        st.session_state.show_report = False
        st.session_state.last_prediction = None

    # -------------------------------
    # SECTION 1: INPUT FORM
    # -------------------------------
    st.title("📊 Personal Performance Forecast")
    st.caption("Advanced AI Analysis System")

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    with st.container():
        st.subheader("📝 Personalized Academic Input")
        colA, colB = st.columns(2)
        
        with colA:
            cat_options = ["Low", "Medium", "High"]
            # Study Hours (5 to 35)
            h_studied = st.number_input("Weekly Study Hours (5-35)", 5, 35,key="h_studied_in")
            # Attendance (0 to 100)
            attendance = st.number_input("Attendance Rate (0-100%)", 0, 100,key="attendance_in")
            # Previous Score (0 to 100)
            prev_score = st.number_input("Previous Score (0-100)", 0, 100,key="prev_score_in")
            # Tutoring Sessions (Categorical)
            tutoring_label = st.selectbox("Tutoring Sessions",cat_options,placeholder="choose level", key="tutoring_in")
            
        with colB:
            cat_options = ["Low", "Medium", "High"]
            parental_label = st.selectbox("Parental Involvement", cat_options,placeholder="choose parental involvement",key="parental_in")
            motivation_label = st.selectbox("Motivation Level", cat_options,placeholder="choose level", key="motivation_in")
            quality_label = st.selectbox("Teacher Quality", cat_options,key="quality_in")
            
            # Map labels to numeric values
            mapping = {"Low": 0, "Medium": 1, "High": 2}
            parental = mapping[parental_label]
            motivation = mapping[motivation_label]
            quality = mapping[quality_label]
            tutoring = mapping[tutoring_label]

        # MATCH FEATURE ORDER IN train.py:
        # [h_studied, attendance, parental, prev_score, motivation, tutoring, quality]
        current_inputs = (h_studied, attendance, parental, prev_score, motivation, tutoring, quality)
        
        # Hide old report if inputs change
        if current_inputs != st.session_state.get("last_inputs", (0,0,0,0,0,0,0)):
            st.session_state.show_report = False

        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- DAILY LIMIT CHECK ---
        already_submitted = has_submitted_today(username)
        
        btn_col1, btn_col2 = st.columns([3, 1])
        with btn_col1:
            if already_submitted:
                st.button("✨ Predict Percentage", use_container_width=True, disabled=True, help="You have already reached your daily prediction limit (1/day).")
                st.info("💡 **Daily Goal**: You've received your forecast for today! Focus on implementing the improvement tips below to maximize your actual results. You can predict again tomorrow.")
                predict_clicked = False
            else:
                predict_clicked = st.button("✨ Predict Percentage", use_container_width=True)
        with btn_col2:
            st.button("🗑️ Clear", on_click=reset_inputs_callback, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # -------------------------------
    # SECTION 2: PREDICTION LOGIC
    # -------------------------------
    if predict_clicked:
        # --- VALIDATION BLOCK ---
        errors = []
        
        # Prevent default prediction if no real data is entered
        if (h_studied == 5.0 and attendance == 0.0 and prev_score == 0.0 and 
            tutoring_label == "Low" and parental_label == "Low" and 
            motivation_label == "Low" and quality_label == "Low"):
            st.warning("📋 **Baseline Intercept Detected**: To ensure accuracy, the system is currently hiding the mathematical baseline ($\\beta_0$) until you provide more descriptive academic input.")
            return

        if not (5 <= h_studied <= 35): errors.append("Study Hours must be between 5 and 35.")
        if not (0 <= attendance <= 100): errors.append("Attendance must be between 0 and 100%.")
        if not (0 <= prev_score <= 100): errors.append("Previous Score must be between 0 and 100.")
        if not (0 <= tutoring <= 3): errors.append("Tutoring Sessions must be between 0 and 3.")
        # Parental, Motivation, and Quality are now validated by selectbox options

        if errors:
            for error in errors:
                st.error(f"⚠️ {error}")
        else:
            try:
                # Load model and scaler
                model = joblib.load("student_model.pkl")
                scaler = joblib.load("scaler.pkl")
            
                # ---------------------------------------------------------
                # STEP: ALIGN FEATURE ORDER AND SCALE
                # Order in train.py: [Hours, Attendance, Parental, Scores, Motivation, Tutoring, Quality]
                # ---------------------------------------------------------
                input_array = np.array([[h_studied, attendance, parental, prev_score, motivation, tutoring, quality]]) / 100.0
                input_scaled = scaler.transform(input_array)
                
                # Perform Prediction
                prediction = float(model.predict(input_scaled)[0])
                prediction = max(0, min(100, prediction))

                # Database Save
                insert_submission(username, h_studied, attendance, prev_score, tutoring, parental, motivation, quality, prediction)
                
                # Status and Styling
                status = 'PASSING' if prediction >= 50 else 'AT RISK'
                status_color = "#43cea2" if status == 'PASSING' else "#ff4b4b"
                
                # Update Session State
                st.session_state.last_inputs = current_inputs
                st.session_state.show_report = True
                st.session_state.last_prediction = prediction
                st.session_state.last_status = (status, status_color)

                # --- RECOMMENDATION ENGINE ---
                tips = []
                if h_studied < 15: tips.append("📚 Try to increase your weekly study hours to at least 20 hours.")
                if attendance < 85: tips.append("🏫 Improving your attendance will significantly boost your grades.")
                if tutoring < 1: tips.append("👨‍🏫 Consider joining tutoring sessions for difficult subjects.")
                if parental == 0: tips.append("👪 Try to involve your parents more in your academic progress.")
                if motivation == 0: tips.append("⚡ Setting small, achievable goals can help improve your motivation.")
                if quality == 0: tips.append("🍎 Look for additional online resources to supplement classroom learning.")
                
                if not tips:
                    tips.append("🌟 You are doing great! Keep up the consistent effort.")
                
                st.session_state.last_tips = tips

                st.session_state.last_report = f"""
=========================================
      ACADEMIC PROGRESS REPORT
=========================================
Student: {display_name}
Forecasted Score: {prediction:.2f}%
Status: {status}
-----------------------------------------
ACADEMIC METRICS:
- Study Hours: {h_studied} (Range: 5-35)
- Attendance: {attendance}%
- Previous Score: {prev_score}%
- Tutoring: {tutoring_label}
-----------------------------------------
HABITS:
- Parental Involvement: {parental_label}
- Motivation Level: {motivation_label}
- Teacher Quality: {quality_label}
-----------------------------------------
RECOMMENDATIONS:
{chr(10).join(['- ' + t for t in tips])}
=========================================
                """
                st.balloons()
                
                # Notify Teachers/Admins ONLY if at risk (< 50%)
                if prediction < 50:
                    notif_msg = f"⚠ AT-RISK ALERT: {display_name} scored {prediction:.2f}% (Threshold: < 50%)"
                    add_notification('admin', 'admin', notif_msg)
                    add_notification('teacher', 'teacher', notif_msg)

            except Exception as e:
                st.error(f"❌ Prediction failed: {e}. Ensure 'student_model.pkl' is correct.")

    # -------------------------------
    # SECTION 3: DISPLAY RESULTS
    # -------------------------------
    if st.session_state.show_report:
        st.divider()
        res = st.session_state.last_prediction
        stat, color = st.session_state.last_status
        
        st.markdown(f"<h2 style='text-align:center; color:{color};'>{stat}: {res:.2f}%</h2>", unsafe_allow_html=True)
        
        # Display Recommendations in UI
        st.subheader("💡 Recommended Improvement Tips")
        tips_html = "<div class='tip-container'>"
        for tip in st.session_state.get("last_tips", []):
            tips_html += f"<div class='tip-card'><p>{tip}</p></div>"
        tips_html += "</div>"
        st.markdown(tips_html, unsafe_allow_html=True)
        st.write("") # Spacer

        st.code(st.session_state.last_report, language='text')
        
        st.download_button(
            label="📥 Download Report Card",
            data=st.session_state.last_report,
            file_name=f"{display_name}_Progress_Report.txt",
            mime="text/plain",
            use_container_width=True
        )

    # -------------------------------
    # SECTION 4: HISTORY & FEEDBACK
    # -------------------------------
    st.divider()
    st.subheader("📜 History & Teacher Feedback")
    
    tab1, tab2 = st.tabs(["Improvement Trend", "Teacher Messages"])
    
    with tab1:
        history_df = get_user_submissions(username)
        if not history_df.empty:
            # Format 'Student Name' to show username only (e.g. lavi@student.com -> Lavi)
            history_df['username'] = history_df['username'].apply(lambda x: x.split('@')[0].capitalize())
            
            # Map numeric values back to labels
            inv_mapping = {0: "Low", 1: "Medium", 2: "High"}
            history_df['parental_involvement'] = history_df['parental_involvement'].map(inv_mapping)
            history_df['motivation_level'] = history_df['motivation_level'].map(inv_mapping)
            history_df['teacher_quality'] = history_df['teacher_quality'].map(inv_mapping)
            history_df['tutoring_sessions'] = history_df['tutoring_sessions'].map(inv_mapping)
            
            # Rename columns to match user request
            history_df = history_df.rename(columns={
                'username': 'Student Name',
                'hours_studied': 'Study Hours',
                'attendance': 'Attendance',
                'parental_involvement': 'Parental Involvement',
                'previous_score': 'Previous Scores',
                'motivation_level': 'Motivation',
                'tutoring_sessions': 'Tutoring Session',
                'teacher_quality': 'Teacher Quality',
                'prediction': 'Prediction',
                'timestamp': 'Timestamp'
            })
            
            # Reorder columns as per user request
            ordered_cols = [
                'Student Name', 'Study Hours', 'Attendance', 'Parental Involvement', 
                'Previous Scores', 'Motivation', 'Tutoring Session', 'Teacher Quality', 
                'Prediction', 'Timestamp'
            ]
            history_df = history_df[ordered_cols]
            
            st.line_chart(history_df.set_index('Timestamp')['Prediction'])
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("No prediction history yet.")

    with tab2:
        notes_df = get_student_notes(username)
        if not notes_df.empty:
            notes_df = notes_df.sort_values('timestamp', ascending=False)
            
            # --- MESSAGE LOG TABLE ---
            st.markdown("##### 📜 Message History")
            log_df = notes_df.copy()
            log_df['Status'] = log_df['is_resolved'].apply(lambda x: "✅ Resolved" if x == 1 else "⏳ Active")
            log_df['Date'] = log_df['timestamp'].dt.strftime('%b %d, %H:%M')
            log_df['From'] = log_df['teacher_name'].apply(lambda x: "Principal" if "PRIVATE_TO_" in x else x.split('@')[0].capitalize())
            
            st.dataframe(
                log_df[['Date', 'From', 'note_content', 'Status']], 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Date": st.column_config.TextColumn("Date", width="small"),
                    "From": st.column_config.TextColumn("Sender"),
                    "note_content": st.column_config.TextColumn("Message", width="large"),
                    "Status": st.column_config.TextColumn("Status")
                }
            )

            # --- NEW MESSAGES (Actionable) ---
            new_notes = notes_df[notes_df['is_resolved'] == 0]
            if not new_notes.empty:
                st.divider()
                st.markdown("##### 📩 New Messages")
                for _, row in new_notes.iterrows():
                    sender = "Principal" if "PRIVATE_TO_" in row['teacher_name'] else row['teacher_name'].split('@')[0].capitalize()
                    with st.chat_message("teacher"):
                        st.markdown(f"**From: {sender}**")
                        st.write(row['note_content'])
                        if st.button("✅ Mark as Read/Resolved", key=f"note_res_{row['id']}"):
                            mark_note_as_resolved(row['id'])
                            st.rerun()
        else:
            st.info("No messages from teachers.")