import streamlit as st
import pandas as pd
from database import (
    get_all_submissions, 
    add_private_teacher_note, 
    get_student_notes, 
    mark_note_as_resolved,
    get_principal_email,
    get_unread_notifications,
    mark_notifications_as_read
)

def studentperformance():
    # --- TOP NOTIFICATIONS ---
    unread_notifs = get_unread_notifications(st.session_state.username, st.session_state.role)
    if not unread_notifs.empty:
        with st.expander(f"🔔 System Alerts ({len(unread_notifs)})", expanded=True):
            for _, row in unread_notifs.iterrows():
                st.info(row['message'])
            if st.button("Mark All Alerts as Read", key="teacher_dash_notif_clear"):
                mark_notifications_as_read(st.session_state.username, st.session_state.role)
                st.rerun()

    st.title("👨‍🏫 Teacher Analysis Dashboard")
    
    # 1. Fetch Data
    df = get_all_submissions()

    if df.empty:
        st.warning("No student data available yet.")
        return

    # --- CLEANING DATA FOR DISPLAY ---
    df['display_name'] = df['username'].apply(lambda x: x.split('@')[0].capitalize())

    # --- TOP LEVEL METRICS ---
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Submissions", len(df))
    col2.metric("Overall Class Avg", f"{df['prediction'].mean():.1f}%")
    col3.metric("At Risk Students (<50%)", len(df[df['prediction'] < 50]))

    # --- TABS ---
    tab1, tab2, tab3, tab4 = st.tabs([
        "📋 All Submissions", 
        "📊 Class Analytics", 
        "🔍 Individual Report Card",
        "🏛️ Principal Messages"
    ])

    # --- TAB 1: ALL SUBMISSIONS ---
    with tab1:
        st.subheader("Complete Student Registry")
        search = st.text_input("Quick Search", placeholder="Type student name...")
        
        if search:
            table_df = df[df['display_name'].str.contains(search, case=False) | 
                          df['username'].str.contains(search, case=False)]
        else:
            table_df = df

        # Updated columns to match your 7-feature model
        display_columns = ['display_name', 'hours_studied', 'attendance', 'previous_score', 'tutoring_sessions', 'prediction']
        st.dataframe(table_df[display_columns], use_container_width=True)
        st.download_button("📥 Export to CSV", table_df.to_csv(index=False).encode('utf-8'), "students_analysis.csv")

    # --- TAB 2: ANALYTICS ---
    with tab2:
        col_left, col_right = st.columns(2)
        with col_left:
            st.write("**Average Student Habits**")
            # Showing average study hours and attendance across the class
            st.bar_chart(df[['hours_studied', 'attendance', 'previous_score']].mean())
        with col_right:
            st.write("**Performance Distribution**")
            def get_grade(x):
                if x >= 75: return "Distinction"
                if x >= 50: return "Pass"
                return "At Risk"
            st.bar_chart(df['prediction'].apply(get_grade).value_counts())

    # --- TAB 3: INDIVIDUAL REPORT ---
    with tab3:
        st.subheader("🔎 Individual Student Insight")
        
        name_to_email = dict(zip(df['display_name'], df['username']))
        selected_name = st.selectbox("Select a student:", ["Select..."] + list(name_to_email.keys()))
        
        if selected_name != "Select...":
            actual_email = name_to_email[selected_name]
            student_data = df[df['username'] == actual_email].iloc[0] # Get latest
            
            # --- ADVICE LOGIC (Fixed for Behavioral Data) ---
            # Finding the weakest behavioral area
            if student_data['attendance'] < 75:
                weakest = "Attendance"
                advice = "Student is missing too many classes. Recommend a parent-teacher meeting."
            elif student_data['hours_studied'] < 15:
                weakest = "Study Habits"
                advice = "Weekly study hours are below the recommended 15-hour threshold."
            elif student_data['previous_score'] < 50:
                weakest = "Foundation"
                advice = "Student struggling with previous concepts. Recommend extra tutoring."
            else:
                weakest = "Consistency"
                advice = "Performance is stable. Encourage maintaining current habits."

            # Visual Comparison Chart
            student_stats = student_data[['hours_studied', 'attendance', 'previous_score']]
            class_avg = df[['hours_studied', 'attendance', 'previous_score']].mean()
            st.line_chart(pd.DataFrame({"Student": student_stats, "Class Average": class_avg}))
            
            # --- PROGRESS REPORT DISPLAY ---
            report_text = f"""
====================================
    TEACHER'S EVALUATION REPORT
====================================
Student Name  : {selected_name}
Predicted End : {student_data['prediction']:.2f}%
Risk Level    : {'LOW' if student_data['prediction'] >= 50 else 'HIGH'}

METRICS:
- Study Hours: {student_data['hours_studied']} hrs/week
- Attendance : {student_data['attendance']}%
- Prev Score : {student_data['previous_score']}%
- Tutoring   : {student_data['tutoring_sessions']} sessions

OBSERVATION:
Weakest Factor: {weakest}
Recommendation: {advice}
====================================
            """
            st.code(report_text, language='text')

            # --- FEEDBACK FORM ---
            st.divider()
            st.subheader(f"✍️ Private Message to {selected_name}")
            with st.form(key=f"note_form_{selected_name}", clear_on_submit=True):
                new_note = st.text_area("Note content", placeholder="This message will appear on the student's dashboard...")
                if st.form_submit_button("Send Note"):
                    if new_note.strip():
                        add_private_teacher_note(actual_email, st.session_state.username, new_note)
                        st.success("✅ Note sent to student!")
                        st.rerun()

            # --- HISTORY ---
            # --- HISTORY TABLE ---
            st.subheader("📜 Note History")
            history_df = get_student_notes(actual_email)
            if not history_df.empty:
                history_df = history_df.sort_values('timestamp', ascending=False)
                
                # Create Display DF
                display_notes = history_df.copy()
                display_notes['Status'] = display_notes['is_resolved'].apply(lambda x: "✅ Resolved" if x == 1 else "⏳ Active")
                display_notes['Date'] = display_notes['timestamp'].dt.strftime('%b %d, %H:%M')
                
                st.dataframe(
                    display_notes[['Date', 'note_content', 'Status']], 
                    use_container_width=True, 
                    hide_index=True,
                    column_config={
                        "Date": st.column_config.TextColumn("Date", width="small"),
                        "note_content": st.column_config.TextColumn("Message Content", width="large"),
                        "Status": st.column_config.TextColumn("Status", width="small")
                    }
                )

                # Individual Delete/Resolve controls can still exist but table gives overview
                with st.expander("🛠️ Manage Notes"):
                    for idx, row in history_df.iterrows():
                        col_msg, col_btn = st.columns([4, 1])
                        with col_msg:
                            st.write(f"**{row['timestamp'].strftime('%b %d')}**: {row['note_content'][:50]}...")
                        with col_btn:
                            if st.button("🗑️ Delete", key=f"del_{row['id']}"):
                                from database import delete_teacher_note
                                delete_teacher_note(actual_email, row['timestamp'])
                                st.rerun()
            else:
                st.info("No previous notes.")
        else:
            st.info("Please select a student to analyze.")

    # --- TAB 4: PRINCIPAL MESSAGES ---
    with tab4:
        st.subheader("🏛️ Private Communications with Principal")
        
        # Convention: PRIVATE_TO_{teacher_email}
        my_private_id = f"PRIVATE_TO_{st.session_state.username}"
        notes_df = get_student_notes(my_private_id)
        
        if not notes_df.empty:
            notes_df = notes_df.sort_values('timestamp', ascending=False)
            
            # --- UNIFIED COMMUNICATION TABLE ---
            st.markdown("##### 📜 Recent Exchange Log")
            comm_df = notes_df.copy()
            comm_df['Status'] = comm_df['is_resolved'].apply(lambda x: "✅ Resolved" if x == 1 else "⏳ Active")
            comm_df['Date'] = comm_df['timestamp'].dt.strftime('%b %d, %H:%M')
            comm_df['Direction'] = comm_df['teacher_name'].apply(lambda x: "📤 Sent" if x == st.session_state.username else "📥 Received")
            
            st.dataframe(
                comm_df[['Date', 'Direction', 'note_content', 'Status']], 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Date": st.column_config.TextColumn("Date", width="small"),
                    "Direction": st.column_config.TextColumn("Type"),
                    "note_content": st.column_config.TextColumn("Message", width="large"),
                    "Status": st.column_config.TextColumn("Status")
                }
            )

            # --- ACTIONABLE ITEMS (New Messages) ---
            new_notes = notes_df[(notes_df['is_resolved'] == 0) & (notes_df['teacher_name'] != st.session_state.username)]
            if not new_notes.empty:
                st.divider()
                st.markdown("##### 📩 Pending Actions")
                for _, row in new_notes.iterrows():
                    with st.chat_message("teacher"):
                        st.write(row['note_content'])
                        if st.button("✅ Mark as Read/Resolved", key=f"prin_res_{row['id']}"):
                            mark_note_as_resolved(row['id'])
                            st.rerun()
            
            # --- REPLY FORM ---
            st.divider()
            principal_email = get_principal_email()
            if principal_email:
                st.subheader("✍️ Send Message to Principal")
                with st.form(key="reply_to_principal_form", clear_on_submit=True):
                    reply_msg = st.text_area("Message Content", placeholder="Type your private message to the Principal...")
                    if st.form_submit_button("Send Private Message"):
                        if reply_msg.strip():
                            target_id = f"PRIVATE_TO_{principal_email}"
                            add_private_teacher_note(target_id, st.session_state.username, reply_msg)
                            st.success("✅ Message sent!")
                            st.rerun()
                        else:
                            st.error("Message cannot be empty.")
        else:
            st.info("No messages from the Principal yet.")
            
            # Allow initiating a message if none exist
            principal_email = get_principal_email()
            if principal_email:
                st.divider()
                st.subheader("✍️ Send Message to Principal")
                with st.form(key="init_to_principal_form", clear_on_submit=True):
                    reply_msg = st.text_area("Message Content", placeholder="Type your private message to the Principal...")
                    if st.form_submit_button("Send Private Message"):
                        if reply_msg.strip():
                            target_id = f"PRIVATE_TO_{principal_email}"
                            add_private_teacher_note(target_id, st.session_state.username, reply_msg)
                            st.success("✅ Message sent to Principal!")
                            st.rerun()
                        else:
                            st.error("Message cannot be empty.")