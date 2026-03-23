# 🎓 College Management System
### Complete Fee Management Solution for Real-World College Usage

---

## 📋 Overview

A full-featured, production-ready College Management System built with **Python (Flask)**, **SQLite3**, and vanilla **HTML/CSS/JavaScript**. Designed for real college administration — not a demo.

---

## 🔧 Technology Stack

| Layer       | Technology                  |
|-------------|----------------------------|
| Backend     | Python 3.x + Flask          |
| Database    | SQLite3 (relational, FK-enabled) |
| Frontend    | HTML5, CSS3, JavaScript (Vanilla) |
| Auth        | Flask Sessions + Werkzeug Password Hashing |
| Architecture | MVC-style (Models / Routes / Templates) |

---

## 📁 Project Structure

```
college_ms/
│
├── app.py                    ← Main Flask application (all routes)
├── database.py               ← DB connection, schema init, helper generators
├── run.py                    ← Easy startup script (auto-opens browser)
├── requirements.txt          ← Python dependencies
│
├── models/
│   ├── __init__.py
│   ├── student_model.py      ← Student CRUD + dashboard stats
│   └── fee_model.py          ← Fee assignment, collection, reports
│
├── templates/
│   ├── base.html             ← Base layout with sidebar + topbar
│   ├── login.html            ← Admin login page
│   ├── dashboard.html        ← Stats + quick actions + recent transactions
│   ├── students.html         ← Student list with search & filters
│   ├── add_student.html      ← Student registration form
│   ├── edit_student.html     ← Edit student information
│   ├── view_student.html     ← Full student profile + fee summary + history
│   ├── assign_fee.html       ← Fee structure assignment form
│   ├── collect_fee.html      ← Fee payment entry form
│   ├── receipt.html          ← Printable fee receipt
│   ├── reports.html          ← Fee reports with multiple filters
│   ├── transaction_report.html ← Complete transaction history
│   ├── change_password.html  ← Admin password change
│   └── error.html            ← 404/500 error pages
│
└── static/
    └── css/
        └── main.css          ← Complete stylesheet (all styles)
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python run.py
```

Or for development with auto-reload:
```bash
python app.py
```

### 3. Access the System
Open your browser and go to: **http://127.0.0.1:5000**

### 4. Login
- **Username:** `admin`
- **Password:** `admin123`

> ⚠️ Change the default password immediately after first login.

---

## 🗄️ Database Schema

### `admins`
| Column     | Type    | Notes                        |
|------------|---------|------------------------------|
| id         | INTEGER | Primary Key                  |
| username   | TEXT    | Unique                       |
| password   | TEXT    | Werkzeug hashed              |
| full_name  | TEXT    |                              |
| created_at | TEXT    | Auto timestamp               |

### `students`
| Column          | Type    | Notes                              |
|-----------------|---------|-------------------------------------|
| id              | INTEGER | Primary Key                         |
| roll_number     | TEXT    | Auto-generated, unique              |
| full_name       | TEXT    |                                     |
| father_name     | TEXT    |                                     |
| gender          | TEXT    | Male / Female / Other               |
| contact_number  | TEXT    |                                     |
| whatsapp_number | TEXT    | Optional                            |
| address         | TEXT    | Optional                            |
| class_name      | TEXT    | First Year / Second Year            |
| faculty         | TEXT    | Pre-Medical / Pre-Engineering / etc.|
| session         | TEXT    | e.g. 2025-2026                      |
| status          | TEXT    | Active / Inactive                   |
| created_at      | TEXT    | Auto timestamp                      |

### `fee_assignments`
| Column           | Type    | Notes                     |
|------------------|---------|---------------------------|
| id               | INTEGER | Primary Key               |
| student_id       | INTEGER | FK → students.id (CASCADE)|
| registration_fee | REAL    | Default 0                 |
| enrollment_fee   | REAL    | Default 0                 |
| college_fee      | REAL    | Default 0                 |
| exam_fee         | REAL    | Default 0                 |
| improvement_fee  | REAL    | Default 0                 |
| other_fee        | REAL    | Default 0                 |
| other_fee_desc   | TEXT    | Description for other fee |
| total_fee        | REAL    | Auto-calculated sum       |

### `fee_collections`
| Column          | Type    | Notes                      |
|-----------------|---------|----------------------------|
| id              | INTEGER | Primary Key                |
| student_id      | INTEGER | FK → students.id (CASCADE) |
| amount_paid     | REAL    | Must be > 0                |
| payment_method  | TEXT    | Cash / Bank / Cheque / etc.|
| receipt_number  | TEXT    | Unique, auto-generated     |
| remarks         | TEXT    | Optional                   |
| collected_by    | TEXT    | Admin name                 |
| collected_at    | TEXT    | Auto timestamp             |

### `academic_sessions`
| Column    | Type    | Notes       |
|-----------|---------|-------------|
| id        | INTEGER | Primary Key |
| session   | TEXT    | Unique      |
| is_active | INTEGER | Default 1   |

---

## 🔐 Security Features

- Password hashing with **Werkzeug PBKDF2**
- **Session-based** authentication (server-side)
- `@login_required` decorator on all protected routes
- **Foreign key constraints** enforced in SQLite
- **Cascade delete** — removing a student removes all fee records
- Input validation on forms (client + server side)
- Duplicate contact number detection per session

---

## 💡 Key Features

### Roll Number Auto-Generation
Format: `YY-CL-FC-NNNN`
- `YY` = Last 2 digits of session start year
- `CL` = F1 (First Year) / F2 (Second Year)
- `FC` = PM / PE / CS / AR
- `NNNN` = Sequential 4-digit number

Example: `25-F1-PM-0001` = First Year, Pre-Medical, 2025-2026, Student #1

### Receipt Number Auto-Generation
Format: `RCP-YYYYMMDD-NNNN`
Example: `RCP-20251015-0003` = Oct 15 2025, 3rd payment of that day

### Partial Fee Payments
- Any amount up to the remaining balance can be paid
- Each payment is recorded as a separate transaction
- Running cumulative balance tracked on every receipt

---

## 📊 Reports Available

1. **Fee Report** — Filterable by Class / Faculty / Session / Individual Student
   - Shows full fee breakdown per student
   - Totals row at the bottom
   - Print-ready

2. **Transaction History** — All payments with date filtering
   - Filterable by Class / Faculty / Session / Date Range
   - Receipt link per transaction

3. **Student Profile Report** — Per-student view with full history

---

## 🎨 Design System

- **Font:** DM Sans (body) + Playfair Display (headings) + JetBrains Mono (numbers/codes)
- **Color Palette:** Navy (#0d1b2a) + Gold (#c9a84c) + Teal (#1a8f7a)
- **Fully responsive** — works on desktop and tablet
- **Print-friendly** — receipts and reports print cleanly (sidebar/buttons hidden)

---

## 🛡️ Production Deployment Notes

1. **Change the secret key** in `app.py`:
   ```python
   app.secret_key = 'your-strong-random-secret-key'
   ```

2. **Change the default admin password** after first login

3. **For production**, run with Gunicorn:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

4. **Database backup** — regularly backup `college_ms.db`

---

## 📞 Default Credentials

| Field    | Value      |
|----------|------------|
| Username | `admin`    |
| Password | `admin123` |

**Change these immediately in production!**
