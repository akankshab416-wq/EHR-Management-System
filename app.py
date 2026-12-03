import streamlit as st
import sqlite3
import pandas as pd
import hashlib
import hmac
import secrets
# Page Configuration
st.set_page_config(
    page_title="Electronic Health Record Management",
    page_icon="🏥",
    layout="wide"
)

# Database Connection
conn = sqlite3.connect("ehr.db", check_same_thread=False)
cursor = conn.cursor()

# Create Users Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT NOT NULL
)
""")
conn.commit()

# Create Patient Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    gender TEXT,
    disease TEXT,
    doctor TEXT
)
""")

conn.commit()
# CREATE MEDICAL HISTORY TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS medical_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    visit_date TEXT,
    symptoms TEXT,
    diagnosis TEXT,
    treatment TEXT,
    medicine TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(id)
)
""")
# First Admin Account Setup
cursor.execute("SELECT COUNT(*) FROM users")
user_count = cursor.fetchone()[0]

if user_count == 0:
    st.title("Create Admin Account")

    with st.form("create_admin_form"):
        new_username = st.text_input("Admin Username")
        new_password = st.text_input("Create Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")
        create_button = st.form_submit_button("Create Admin")

    if create_button:
        if not new_username.strip() or len(new_password) < 12:
            st.error("Enter a username and a password of at least 12 characters.")
        elif new_password != confirm_password:
            st.error("Passwords do not match.")
        else:
            salt = secrets.token_bytes(16)
            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                new_password.encode("utf-8"),
                salt,
                600000
            ).hex()

            cursor.execute(
                "INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                (new_username.strip(), password_hash, salt.hex(), "admin")
            )
            conn.commit()
            st.success("Admin account created successfully!")
            st.rerun()

    st.stop()

# Admin and Doctor Login System

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:

    st.title("EHR Login")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        login_button = st.form_submit_button("Login")

    if login_button:

        cursor.execute(
            "SELECT password_hash, salt, role FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()

        if user:
            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(user[1]),
                600000
            ).hex()

            if hmac.compare_digest(password_hash, user[0]) and user[2] in ("admin", "doctor"):
                st.session_state["authenticated"] = True
                st.session_state["role"] = user[2]
                st.session_state["username"] = username
                st.success("Login Successful!")
                st.rerun()
            else:
                st.error("Invalid username or password!")

        else:
            st.error("Invalid username or password!")

    st.stop()
conn.commit()
# Main Title
st.title("🏥 Electronic Health Record Management System")
st.write("A digital system for managing patient health records.")

# Sidebar Menu
st.sidebar.header("Menu")

# Role Based Menu

if st.session_state["role"] == "admin":

    menu_options = [
        "Home",
        "Add Patient",
        "View Patients",
        "Search Patient",
        "Update Patient",
        "Delete Patient",
        "Download Records",
        "Medical History"
    ]

else:

    menu_options = ["Doctor Home", "Medical History"]

menu = st.sidebar.selectbox(
    "Select an option",
    menu_options
)

if menu == "Doctor Home":
    st.title("Doctor Portal")
    st.success("Doctor login successful!")

    st.subheader("My Assigned Patients")

    cursor.execute(
        "SELECT id, name, age, gender, disease FROM patients WHERE doctor = ?",
        (st.session_state["username"],)
    )

    doctor_patients = cursor.fetchall()

    if doctor_patients:
        st.dataframe(
            [
                {
                    "Patient ID": row[0],
                    "Name": row[1],
                    "Age": row[2],
                    "Gender": row[3],
                    "Disease": row[4]
                }
                for row in doctor_patients
            ]
        )
    else:
        st.info("No patients assigned to you yet.")
# Admin Only - Create Doctor Account

if st.session_state["role"] == "admin":

    with st.sidebar.expander("Create Doctor Account"):

        with st.form("create_doctor_form"):

            doctor_username = st.text_input("Doctor Username")
            doctor_password = st.text_input(
                "Doctor Password",
                type="password"
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            create_button = st.form_submit_button("Create Doctor")

        if create_button:

            if not doctor_username.strip():
                st.sidebar.error("Enter Doctor Username")

            elif len(doctor_password) < 12:
                st.sidebar.error("Password must be at least 12 characters")

            elif doctor_password != confirm_password:
                st.sidebar.error("Passwords do not match")

            else:
                salt = secrets.token_bytes(16)

                password_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    doctor_password.encode("utf-8"),
                    salt,
                    600000
                ).hex()

                try:
                    cursor.execute("""
                        INSERT INTO users
                        (username, password_hash, salt, role)
                        VALUES (?, ?, ?, ?)
                    """, (
                        doctor_username.strip(),
                        password_hash,
                        salt.hex(),
                        "doctor"
                    ))

                    conn.commit()
                    st.sidebar.success("Doctor account created!")

                except sqlite3.IntegrityError:
                    st.sidebar.error("Username already exists")
# Logout Button

if st.sidebar.button("Logout"):
    st.session_state["authenticated"] = False
    st.rerun()

# HOME PAGE - DASHBOARD
if menu == "Home":

    st.title("🏥 EHR Management Dashboard")

    st.write("Welcome to Electronic Health Record Management System")

    # Total Patients
    cursor.execute("SELECT COUNT(*) FROM patients")
    total_patients = cursor.fetchone()[0]

    # Male Patients
    cursor.execute(
        "SELECT COUNT(*) FROM patients WHERE LOWER(gender) = 'male'"
    )
    male_patients = cursor.fetchone()[0]

    # Female Patients
    cursor.execute(
        "SELECT COUNT(*) FROM patients WHERE LOWER(gender) = 'female'"
    )
    female_patients = cursor.fetchone()[0]

    # Dashboard Metrics
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Patients", total_patients)
    col2.metric("Male Patients", male_patients)
    col3.metric("Female Patients", female_patients)

    st.divider()

    # Disease Overview
    st.subheader("📊 Disease Overview")

    cursor.execute("""
        SELECT disease, COUNT(*)
        FROM patients
        GROUP BY disease
    """)

    disease_data = cursor.fetchall()

    if disease_data:

        df = pd.DataFrame(
            disease_data,
            columns=["Disease", "Patients"]
        )

        st.bar_chart(
            df.set_index("Disease")
        )

    else:
        st.info("No patient records available.")

    st.divider()

    # Recent Patient Records
    st.subheader("📋 Recent Patient Records")

    cursor.execute("""
        SELECT id, name, age, gender, disease, doctor
        FROM patients
        ORDER BY id DESC
        LIMIT 5
    """)

    recent_patients = cursor.fetchall()

    if recent_patients:

        df_recent = pd.DataFrame(
            recent_patients,
            columns=[
                "Patient ID",
                "Patient Name",
                "Age",
                "Gender",
                "Disease",
                "Doctor"
            ]
        )

        st.dataframe(df_recent, use_container_width=True)

    else:
        st.info("No patient records available.")


# ADD PATIENT
elif menu == "Add Patient":

    st.header("Add Patient Record")

    with st.form("patient_form"):

        name = st.text_input("Patient Name")

        age = st.number_input(
            "Age",
            min_value=0,
            max_value=120,
            step=1
        )

        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"]
        )

        disease = st.text_input("Disease / Health Problem")

        cursor.execute(
            "SELECT username FROM users WHERE role = 'doctor' ORDER BY username"
        )

        doctor_list = [row[0] for row in cursor.fetchall()]

        if doctor_list:
            doctor = st.selectbox("Assign Doctor", doctor_list)
        else:
            st.warning("Please create a doctor account first.")
            doctor = ""            
        submit = st.form_submit_button("Save Patient Record")

        if submit:

            if name.strip() and doctor:

                cursor.execute("""
                INSERT INTO patients
                (name, age, gender, disease, doctor)
                VALUES (?, ?, ?, ?, ?)
                """, (name, age, gender, disease, doctor))

                conn.commit()

                st.success("Patient record saved successfully!")

            else:

                st.warning("Please enter patient name and select a doctor.")

# VIEW PATIENTS
elif menu == "View Patients":

    st.header("Patient Records")

    cursor.execute("SELECT * FROM patients")

    records = cursor.fetchall()

    if records:

        df = pd.DataFrame(
            records,
            columns=[
                "Patient ID",
                "Patient Name",
                "Age",
                "Gender",
                "Disease",
                "Doctor"
            ]
        )

        st.success(f"Total Patients: {len(records)}")

        st.dataframe(df, use_container_width=True)

    else:

        st.info("No patient records available.")
# SEARCH PATIENT
elif menu == "Search Patient":

    st.header("🔍 Search Patient")

    search_id = st.number_input(
        "Enter Patient ID",
        min_value=1,
        step=1
    )

    if st.button("Search"):

        cursor.execute(
            "SELECT * FROM patients WHERE id = ?",
            (search_id,)
        )

        patient = cursor.fetchone()

        if patient:
            st.success("Patient Record Found!")

            st.write("Patient ID:", patient[0])
            st.write("Patient Name:", patient[1])
            st.write("Age:", patient[2])
            st.write("Gender:", patient[3])
            st.write("Disease:", patient[4])
            st.write("Doctor:", patient[5])

        else:
            st.warning("Patient record not found.")
           
# UPDATE PATIENT
elif menu == "Update Patient":

    st.header("✏️ Update Patient")

    update_id = st.number_input(
        "Enter Patient ID to Update",
        min_value=1,
        step=1
    )

    if st.button("Load Patient"):

        cursor.execute(
            "SELECT * FROM patients WHERE id = ?",
            (update_id,)
        )

        patient = cursor.fetchone()

        if patient:
            st.success("Patient Record Found!")

            st.session_state["update_patient"] = patient

        else:
            st.error("Patient record not found.")

    if "update_patient" in st.session_state:

        patient = st.session_state["update_patient"]

        st.subheader("Edit Patient Details")

        with st.form("update_patient_form"):

            name = st.text_input(
                "Patient Name",
                value=patient[1]
            )

            age = st.number_input(
                "Age",
                min_value=1,
                value=int(patient[2])
            )

            gender = st.text_input(
                "Gender",
                value=patient[3]
            )

            disease = st.text_input(
                "Disease / Health Problem",
                value=patient[4]
            )

            doctor = st.text_input(
                "Doctor Name",
                value=patient[5]
            )

            update_button = st.form_submit_button(
                "Update Patient Record"
            )

            if update_button:

                cursor.execute(
                    """UPDATE patients
                    SET name = ?, age = ?, gender = ?,
                    disease = ?, doctor = ?
                    WHERE id = ?""",
                    (
                        name,
                        age,
                        gender,
                        disease,
                        doctor,
                        patient[0]
                    )
                )

                conn.commit()

                st.success("Patient Record Updated Successfully!")

                del st.session_state["update_patient"]


# DELETE PATIENT
elif menu == "Delete Patient":

    st.header("🗑️ Delete Patient")

    delete_id = st.number_input(
        "Enter Patient ID to Delete",
        min_value=1,
        step=1
    )

    cursor.execute(
        "SELECT * FROM patients WHERE id = ?",
        (delete_id,)
    )

    patient = cursor.fetchone()

    if patient:

        st.success("Patient Record Found!")

        st.write("Patient ID:", patient[0])
        st.write("Patient Name:", patient[1])
        st.write("Age:", patient[2])
        st.write("Disease:", patient[4])

        confirm = st.checkbox(
            "I confirm that I want to delete this patient",
            key=f"confirm_delete_{delete_id}"
        )

        if st.button("Delete Patient Record"):

            if confirm:

                cursor.execute(
                    "DELETE FROM patients WHERE id = ?",
                    (delete_id,)
                )

                conn.commit()

                st.success(
                    "Patient Record Deleted Successfully!"
                )

            else:
                st.warning(
                    "Please confirm before deleting the record."
                )

    else:
        st.warning("Patient record not found.")

# DOWNLOAD PATIENT RECORDS

elif menu == "Download Records":

    st.header("📥 Download Patient Records")

    cursor.execute("SELECT * FROM patients")
    data = cursor.fetchall()

    if data:

        df = pd.DataFrame(
            data,
            columns=["Patient ID", "Patient Name", "Age",
                     "Gender", "Disease", "Doctor"]
        )

        st.success("Patient records ready for download!")

        st.dataframe(df)

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Records as CSV",
            data=csv,
            file_name="patient_records.csv",
            mime="text/csv"
        )

    else:
        st.warning("No patient records available.")


# MEDICAL HISTORY

elif menu == "Medical History":

    st.header("🏥 Patient Medical History")

    # Show delete success message
    if "history_delete_message" in st.session_state:
        st.success(st.session_state.pop("history_delete_message"))

    # Get patients according to user role
    if st.session_state["role"] == "admin":
        patients_df = pd.read_sql_query(
            "SELECT id, name FROM patients",
            conn
        )
    else:
        patients_df = pd.read_sql_query(
            "SELECT id, name FROM patients WHERE doctor = ?",
            conn,
            params=(st.session_state["username"],)
        )
        
    if not patients_df.empty:

        patient_options = {
            f"{row['id']} - {row['name']}": int(row['id'])
            for _, row in patients_df.iterrows()
        }

        selected_patient = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        patient_id = patient_options[selected_patient]

        # ADD MEDICAL HISTORY
        st.subheader("Add Medical History")

        with st.form("medical_history_form"):

            visit_date = st.date_input("Visit Date")
            symptoms = st.text_area("Symptoms")
            diagnosis = st.text_input("Diagnosis")
            treatment = st.text_area("Treatment Details")
            medicine = st.text_input("Prescribed Medicine")

            submit = st.form_submit_button(
                "Save Medical History"
            )

            if submit:

                cursor.execute("""
                    INSERT INTO medical_history
                    (patient_id, visit_date, symptoms,
                        diagnosis, treatment, medicine)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    patient_id,
                    str(visit_date),
                    symptoms,
                    diagnosis,
                    treatment,
                    medicine
                ))

                conn.commit()

                st.success(
                    "Medical History Saved Successfully!"
                )

        # VIEW MEDICAL HISTORY
        st.subheader("Previous Medical History")

        history_df = pd.read_sql_query("""
            SELECT
                history_id AS 'Record ID',
                visit_date AS 'Visit Date',
                symptoms AS 'Symptoms',
                diagnosis AS 'Diagnosis',
                treatment AS 'Treatment',
                medicine AS 'Medicine'
            FROM medical_history
            WHERE patient_id = ?
            ORDER BY visit_date DESC
        """, conn, params=(patient_id,))

        if not history_df.empty:

            st.dataframe(
                history_df,
                use_container_width=True
            )

        else:

            st.info("No Medical History Found.")

        # SEARCH MEDICAL HISTORY
        st.subheader("🔍 Search Medical History")

        search_id = st.number_input(
            "Enter Medical History Record ID",
            min_value=1,
            step=1,
            key="search_history_id"
        )

        if st.button("Search History"):

            cursor.execute("""
                SELECT * FROM medical_history
                WHERE history_id = ? AND patient_id = ?
            """, (int(search_id), patient_id))

            record = cursor.fetchone()

            if record:

                st.success("Medical History Record Found!")

                st.write("Record ID:", record[0])
                st.write("Patient ID:", record[1])
                st.write("Visit Date:", record[2])
                st.write("Symptoms:", record[3])
                st.write("Diagnosis:", record[4])
                st.write("Treatment:", record[5])
                st.write("Medicine:", record[6])

            else:

                st.warning("Medical History Record Not Found.")

        # DELETE MEDICAL HISTORY
        st.subheader("🗑️ Delete Medical History")

        delete_id = st.number_input(
            "Enter Record ID to Delete",
            min_value=1,
            step=1,
            key="delete_history_id"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this record."
        )

        if st.button("Delete Medical History"):

            if confirm_delete:

                cursor.execute("""
                    DELETE FROM medical_history
                    WHERE history_id = ? AND patient_id = ?
                """, (int(delete_id), patient_id))

                conn.commit()

                if cursor.rowcount > 0:

                    st.session_state["history_delete_message"] = (
                        "Medical History Deleted Successfully!"
                    )

                    st.rerun()

                else:

                    st.warning("Medical History Record Not Found.")

            else:

                st.warning("Please confirm before deleting.")

        # UPDATE MEDICAL HISTORY

        st.subheader("✏️ Update Medical History")

        update_id = st.number_input(
            "Enter Medical History Record ID to Update",
            min_value=1,
            step=1,
            key="update_history_id"
        )

        if st.button("Load History"):

            cursor.execute("""
                SELECT * FROM medical_history
                WHERE history_id = ? AND patient_id = ?
            """, (int(update_id), patient_id))

            record = cursor.fetchone()

            if record:
                st.session_state["edit_history"] = record
                st.success("Medical History Record Found!")
            else:
                st.warning("Medical History Record Not Found!")

        if "edit_history" in st.session_state:

            record = st.session_state["edit_history"]

            with st.form("update_history_form"):

                symptoms = st.text_area(
                    "Symptoms",
                    value=str(record[3] or "")
                )

                diagnosis = st.text_input(
                    "Diagnosis",
                    value=str(record[4] or "")
                )

                treatment = st.text_area(
                    "Treatment Details",
                    value=str(record[5] or "")
                )

                medicine = st.text_input(
                    "Prescribed Medicine",
                    value=str(record[6] or "")
                )

                submit_update = st.form_submit_button(
                    "Update Medical History"
                )

                if submit_update:

                    cursor.execute("""
                        UPDATE medical_history
                        SET symptoms = ?,
                            diagnosis = ?,
                            treatment = ?,
                            medicine = ?
                        WHERE history_id = ? AND patient_id = ?
                    """, (
                        symptoms,
                        diagnosis,
                        treatment,
                        medicine,
                        record[0],
                        record[1]
                    ))

                    conn.commit()

                    st.success(
                        "Medical History Updated Successfully!"
                    )

                    st.session_state.pop("edit_history", None)

                    st.rerun()

    else:

        st.warning("Please add a patient first.")
