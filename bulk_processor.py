import pandas as pd
import streamlit as st
from database import (
    get_connection,
    register_student,
    add_notification
)

def process_bulk_upload(uploaded_file):
    """Processes the uploaded CSV file for bulk student enrollment only."""
    try:
        df = pd.read_csv(uploaded_file)
        
        # Smarter column detection
        target_col = None
        if 'Name' in df.columns:
            target_col = 'Name'
        else:
            # Look for common variations
            for col in df.columns:
                if 'name' in col.lower() or 'student' in col.lower():
                    target_col = col
                    break
            # Fallback to first column if no match found
            if not target_col and len(df.columns) > 0:
                target_col = df.columns[0]

        if not target_col:
            return False, "❌ Could not find a Name column in the CSV."

        results = {"success": 0, "failed": 0, "registered": 0, "details": [], "enrolled_users": []}
        
        conn = get_connection()
        cursor = conn.cursor()

        for idx, row in df.iterrows():
            try:
                name = str(row[target_col]).strip()
                if not name:
                    continue
                
                # Generate unique username
                base_clean = name.lower().replace(" ", "").replace(".", "")
                email = f"{base_clean}@student.com"
                
                # Loop to find unique email
                counter = 1
                while True:
                    cursor.execute("SELECT username FROM users WHERE username = %s", (email,))
                    if not cursor.fetchone():
                        break
                    email = f"{base_clean}{counter}@student.com"
                    counter += 1

                # Register new student with default password: Student@2026
                success, msg = register_student(email, "Student@2026")
                if success:
                    results["registered"] += 1
                    results["success"] += 1
                    conn.commit() # Refresh read-view for next unique check
                    
                    # Notification for enrollment
                    display_name = name.capitalize()
                    notif_msg = f"🎓 Student enrolled: {display_name} ({email})"
                    add_notification('admin', 'admin', notif_msg)

                    # Track for download results
                    results["enrolled_users"].append({
                        "Name": name,
                        "Email": email,
                        "Password": "Student@2026"
                    })
                else:
                    results["failed"] += 1
                    results["details"].append(f"Row {idx+2} ({name}): {msg}")

            except Exception as e:
                results["failed"] += 1
                results["details"].append(f"Row {idx+2}: {str(e)}")

        conn.close()
        return True, results

    except Exception as e:
        return False, f"❌ Error processing file: {e}"

def get_sample_csv():
    """Generates a sample CSV template for enrollment."""
    data = {
        'Name': ['ram', 'hari', 'sita']
    }
    return pd.DataFrame(data).to_csv(index=False)
