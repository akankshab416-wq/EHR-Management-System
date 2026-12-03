
import sqlite3
import hashlib
import secrets
import getpass

conn = sqlite3.connect("ehr.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT NOT NULL
)
""")

def hash_password(password):
    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return password_hash.hex(), salt.hex()


username = input("Enter Admin Username: ").strip()
password = getpass.getpass("Enter Admin Password: ")
confirm = getpass.getpass("Confirm Password: ")

if not username or len(password) < 12:
    print("Username required and password must be at least 12 characters.")

elif password != confirm:
    print("Passwords do not match.")

else:
    password_hash, salt = hash_password(password)

    try:
        cursor.execute("""
        INSERT INTO users
        (username, password_hash, salt, role)
        VALUES (?, ?, ?, ?)
        """, (username, password_hash, salt, "admin"))

        conn.commit()
        print("Admin account created successfully!")

    except sqlite3.IntegrityError:
        print("Username already exists.")

conn.close()
