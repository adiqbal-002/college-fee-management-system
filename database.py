

import sqlite3
import os
from werkzeug.security import generate_password_hash

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'college_ms.db')


def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # Enforce FK constraints
    return conn


def init_db():
    """Initialize database schema. Safe to run multiple times (IF NOT EXISTS)."""
    conn = get_db()
    cursor = conn.cursor()

    # ─── Admins Table ─────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            full_name   TEXT    NOT NULL DEFAULT 'Administrator',
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # ─── Students Table ────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_number     TEXT    NOT NULL UNIQUE,
            full_name       TEXT    NOT NULL,
            father_name     TEXT    NOT NULL,
            gender          TEXT    NOT NULL CHECK(gender IN ('Male','Female','Other')),
            contact_number  TEXT    NOT NULL,
            whatsapp_number TEXT,
            address         TEXT,
            class_name      TEXT    NOT NULL CHECK(class_name IN ('First Year','Second Year')),
            faculty         TEXT    NOT NULL CHECK(faculty IN ('Pre-Medical','Pre-Engineering','Computer Science','Arts')),
            session         TEXT    NOT NULL,
            status          TEXT    NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Inactive')),
            created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # ─── Fee Assignments Table ─────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fee_assignments (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id          INTEGER NOT NULL UNIQUE,
            registration_fee    REAL    NOT NULL DEFAULT 0,
            enrollment_fee      REAL    NOT NULL DEFAULT 0,
            college_fee         REAL    NOT NULL DEFAULT 0,
            exam_fee            REAL    NOT NULL DEFAULT 0,
            improvement_fee     REAL    NOT NULL DEFAULT 0,
            other_fee           REAL    NOT NULL DEFAULT 0,
            other_fee_desc      TEXT,
            total_fee           REAL    NOT NULL DEFAULT 0,
            created_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    # ─── Fee Collections Table ─────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fee_collections (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id      INTEGER NOT NULL,
            amount_paid     REAL    NOT NULL CHECK(amount_paid > 0),
            payment_method  TEXT    NOT NULL DEFAULT 'Cash' CHECK(payment_method IN ('Cash','Bank Transfer','Cheque','Online')),
            receipt_number  TEXT    NOT NULL UNIQUE,
            remarks         TEXT,
            collected_by    TEXT    NOT NULL DEFAULT 'Admin',
            collected_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    # ─── Sessions/Academic Years Reference Table ───────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS academic_sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session     TEXT    NOT NULL UNIQUE,
            is_active   INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # ─── Seed Default Admin ────────────────────────────────────────────────────
    existing = cursor.execute("SELECT id FROM admins WHERE username = 'admin'").fetchone()
    if not existing:
        cursor.execute(
            "INSERT INTO admins (username, password, full_name) VALUES (?, ?, ?)",
            ('admin', generate_password_hash('admin123'), 'System Administrator')
        )

    # ─── Seed Default Sessions ─────────────────────────────────────────────────
    default_sessions = ['2023-2024', '2024-2025', '2025-2026', '2026-2027']
    for s in default_sessions:
        cursor.execute(
            "INSERT OR IGNORE INTO academic_sessions (session) VALUES (?)", (s,)
        )

    conn.commit()
    conn.close()
    print("[DB] Database initialized successfully.")


def generate_roll_number(class_name, faculty, session):
    """Generate a unique, human-readable roll number."""
    conn = get_db()
    # Map faculty to abbreviation
    faculty_map = {
        'Pre-Medical': 'PM',
        'Pre-Engineering': 'PE',
        'Computer Science': 'CS',
        'Arts': 'AR'
    }
    class_map = {'First Year': 'F1', 'Second Year': 'F2'}
    year = session.split('-')[0][-2:]  # Last 2 digits of start year
    prefix = f"{year}-{class_map.get(class_name,'XX')}-{faculty_map.get(faculty,'XX')}"

    # Count existing students with this prefix
    count = conn.execute(
        "SELECT COUNT(*) FROM students WHERE roll_number LIKE ?",
        (f"{prefix}-%",)
    ).fetchone()[0]
    conn.close()

    return f"{prefix}-{str(count + 1).zfill(4)}"


def generate_receipt_number():
    """Generate a unique receipt number based on timestamp + sequence."""
    conn = get_db()
    from datetime import datetime
    date_str = datetime.now().strftime('%Y%m%d')
    count = conn.execute(
        "SELECT COUNT(*) FROM fee_collections WHERE collected_at LIKE ?",
        (f"{datetime.now().strftime('%Y-%m-%d')}%",)
    ).fetchone()[0]
    conn.close()
    return f"RCP-{date_str}-{str(count + 1).zfill(4)}"
