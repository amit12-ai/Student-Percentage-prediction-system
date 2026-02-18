import streamlit as st
import pandas as pd
from database import (
    get_current_secret_key, 
    update_secret_key, 
    clear_all_submissions, 
    get_connection,
    reset_user_password,
    delete_user,
    get_unread_notifications,       
    mark_notifications_as_read,
    add_private_teacher_note,
    add_notification,
    mark_note_as_resolved
)

def admin_page():
    # --- SIDEBAR: REPLIES MONITOR ---
    with st.sidebar.expander("📩 Replies & Alerts", expanded=True):
        replies = get_unread_notifications(st.session_state.username, 'admin')
        
        if not replies.empty:
            for _, row in replies.iterrows():
                st.info(row['message'])
            
            if st.button("Mark All as Read", key="clear_replies"):
                mark_notifications_as_read(st.session_state.username, 'admin')
                st.rerun()
        else:
            st.write("No new notifications.")

    # --- MAIN UI ---
    st.title("🔑 Principal's Control Panel")
    st.caption("Global system oversight and security management.")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "⚙️ Registration", 
        "👥 Users", 
        "🔄 Password Reset",
        "🚨 Danger Zone",
        "👨‍🏫 Teacher Oversight",
        "🤫 Private Logs",
    ])

    # --- TAB 1: Registration Settings ---
    with tab1:
        st.subheader("Update Teacher Signup Key")
        current_key = get_current_secret_key()
        st.info(f"**Active Secret Key:** `{current_key}`")
    
        new_key = st.text_input("New Secret Key", type="password", key="admin_new_key")
        confirm_key = st.text_input("Confirm New Key", type="password", key="admin_confirm_key")
    
        if st.button("Apply New Key"):
            if new_key and new_key == confirm_key:
                update_secret_key(new_key)
                st.success("✅ System Key Updated!")
                st.rerun() 
            else:
                st.error("❌ Keys do not match or are empty.")

        st.divider()
        # --- BULK ENROLLMENT INTEGRATION ---
        from bulk_processor import process_bulk_upload, get_sample_csv
        st.subheader("📤 Bulk Student Enrollment")
        st.markdown("""
        Upload a CSV file to enroll multiple students at once.
        - **Automatic Registration**: Professional usernames will be generated (e.g., `ram@student.com`).
        - **Initial Password**: Assigned the default password `student@2026`.
        - **Security**: Students will be forced to change their password on first login.
        """)
        
        # Sample Download
        st.download_button(
            "📥 Download CSV Template",
            data=get_sample_csv(),
            file_name="bulk_prediction_template.csv",
            mime="text/csv"
        )
        
        uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
        
        if uploaded_file is not None:
            if st.button("🚀 Start Bulk Enrollment", key="registration_bulk_btn"):
                with st.spinner("Enrolling students..."):
                    success, result = process_bulk_upload(uploaded_file)
                    
                    if success:
                        st.success(f"✅ Processing Complete!")
                        col1, col2 = st.columns(2)
                        col1.metric("Processed", result["success"])
                        col2.metric("New Students", result["registered"])
                        
                        # --- DOWNLOAD RESULTS BUTTON ---
                        if result["enrolled_users"]:
                            enrolled_df = pd.DataFrame(result["enrolled_users"])
                            csv_data = enrolled_df.to_csv(index=False)
                            st.divider()
                            st.success("📝 All set! You can download the enrollment details below to share with your students.")
                            st.download_button(
                                label="📥 Download Enrolled Credentials",
                                data=csv_data,
                                file_name="enrolled_students.csv",
                                mime="text/csv"
                            )
                        st.balloons()
                    else:
                        st.error(result)

    # --- TAB 2: User Management ---
    with tab2:
        st.subheader("Registered System Users")
        conn = get_connection()
        users_df = pd.read_sql("SELECT id, username, role FROM users", conn)
        conn.close()

        users_df['Name'] = users_df['username'].apply(lambda x: x.split("@")[0].capitalize())
        # Filter out the current logged-in principal from the deletion list
        display_df = users_df[users_df['username'] != st.session_state.username]

        st.dataframe(display_df[['Name', 'username', 'role']], use_container_width=True, hide_index=True)
        
        st.divider()
        st.subheader("🗑️ Remove Account")
        user_to_delete = st.selectbox("Select User to Delete", ["None"] + display_df['username'].tolist())
        
        if st.button("Delete Selected User"):
            if user_to_delete != "None":
                success, msg = delete_user(user_to_delete)
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- TAB 3: Password Reset ---
    with tab3:
        st.subheader("🔄 Account Recovery")
        target_user = st.text_input("User Email (Full)")
        reset_pass = st.text_input("New Temporary Password", type="password")
        if st.button("Confirm Reset"):
            if target_user and reset_pass:
                success, msg = reset_user_password(target_user, reset_pass)
                if success: st.success(msg)
                else: st.error(msg)

    # --- TAB 4: Danger Zone ---
    with tab4:
        st.subheader("System Reset")
        st.error("⚠️ Irreversible Action: This wipes all student prediction records.")
        if st.button("🔥 Wipe All Student Prediction Data"):
            st.session_state.confirm_factory_reset = True
            
        if st.session_state.get("confirm_factory_reset"):
            st.warning("Are you absolutely sure?")
            if st.button("YES, WIPE EVERYTHING"):
                clear_all_submissions()
                st.session_state.confirm_factory_reset = False
                st.success("All data wiped.")
                st.rerun()

    # --- TAB 5: Teacher Oversight (Student Notes Only) ---
    with tab5: 
        st.subheader("👨‍🏫 Student Feedback Monitor")
        conn = get_connection()
        # Fetch notes where the recipient is actually a student (Role-based filtering)
        raw_notes_df = pd.read_sql("""
            SELECT n.teacher_name, n.student_username, n.note_content, n.timestamp 
            FROM notes n
            JOIN users u ON n.student_username = u.username
            WHERE u.role = 'student' AND n.student_username NOT LIKE 'PRIVATE_TO_%' 
            ORDER BY n.timestamp DESC
        """, conn)
        conn.close()

        if not raw_notes_df.empty:
            raw_notes_df['Teacher'] = raw_notes_df['teacher_name'].apply(lambda x: x.split("@")[0].capitalize())
            raw_notes_df['Student'] = raw_notes_df['student_username'].apply(lambda x: x.split("@")[0].capitalize())
            
            st.dataframe(raw_notes_df[['Teacher', 'Student', 'note_content', 'timestamp']], use_container_width=True, hide_index=True)
        else:
            st.info("No student feedback recorded yet.")

    # --- TAB 6: Private Communications ---
    with tab6:
        st.subheader("🤫 Private Teacher-Principal Logs")
        
        with st.expander("✉️ Send Private Message to Teacher"):
            conn = get_connection()
            teachers_df = pd.read_sql("SELECT username FROM users WHERE role='teacher'", conn)
            conn.close()
            
            with st.form(key="admin_private_msg_form", clear_on_submit=True):
                selected_teacher = st.selectbox("Select Teacher", teachers_df['username'].tolist() if not teachers_df.empty else ["No Teachers Found"])
                reply_msg = st.text_area("Message Content", placeholder="Type your private message here...")
                
                if st.form_submit_button("Send Private Message"):
                    if reply_msg.strip() and selected_teacher != "No Teachers Found":
                        # Use PRIVATE_TO_ prefix for database storage
                        target_db_id = f"PRIVATE_TO_{selected_teacher}"
                        add_private_teacher_note(target_db_id, st.session_state.username, reply_msg)
                        # Notification is already triggered by add_private_teacher_note in database.py
                        st.success("✅ Message sent!")
                        st.rerun()
                    else:
                        st.error("Message cannot be empty.")

        st.divider()
        st.markdown("### 📜 Communication History")
        
        # Convention: Show all private communications involving the principal
        pref = f"PRIVATE_TO_{st.session_state.username}"
        conn = get_connection()
        private_df = pd.read_sql(f"""
            SELECT id, teacher_name, student_username, note_content, timestamp, is_resolved, resolved_at 
            FROM notes 
            WHERE (student_username = %s OR teacher_name = %s)
            AND student_username LIKE 'PRIVATE_TO_%'
            ORDER BY timestamp DESC
        """, conn, params=(pref, st.session_state.username))
        conn.close()

        if not private_df.empty:
            st.markdown("#### 📜 Full Communication Log")
            
            log_df = private_df.copy()
            log_df['Status'] = log_df['is_resolved'].apply(lambda x: "✅ Resolved" if x == 1 else "⏳ Active")
            log_df['Date'] = log_df['timestamp'].dt.strftime('%b %d, %H:%M')
            log_df['From'] = log_df['teacher_name'].apply(lambda x: x.split('@')[0].capitalize())
            log_df['To'] = log_df['student_username'].apply(lambda x: x.replace("PRIVATE_TO_", "").split('@')[0].capitalize())
            
            st.dataframe(
                log_df[['Date', 'From', 'To', 'note_content', 'Status']], 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Date": st.column_config.TextColumn("Date", width="small"),
                    "From": st.column_config.TextColumn("Sender"),
                    "To": st.column_config.TextColumn("Recipient"),
                    "note_content": st.column_config.TextColumn("Message", width="large"),
                    "Status": st.column_config.TextColumn("Status")
                }
            )

            # --- ACTIONABLE ITEMS (New for me) ---
            active_for_me = private_df[(private_df['is_resolved'] == 0) & (private_df['student_username'] == pref)]
            if not active_for_me.empty:
                st.divider()
                st.markdown("#### 📩 Pending Responses")
                for _, row in active_for_me.iterrows():
                    from_name = row['teacher_name'].split('@')[0].capitalize()
                    with st.chat_message("teacher"):
                        st.markdown(f"**From: {from_name}**")
                        st.write(row['note_content'])
                        if st.button(f"✅ Mark Resolved", key=f"admin_res_{row['id']}"):
                            mark_note_as_resolved(row['id'])
                            st.rerun()
            else:
                st.write("")
        else:
            st.info("No private messages found.")
