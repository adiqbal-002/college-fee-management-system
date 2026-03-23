"""
Fee Model — Fee assignment, collection, and reporting operations.
"""

from database import get_db, generate_receipt_number


# ─── FEE ASSIGNMENT ────────────────────────────────────────────────────────────

def assign_fee(student_id, data):
    """Assign or update fee structure for a student."""
    conn = get_db()

    reg_fee     = float(data.get('registration_fee', 0) or 0)
    enr_fee     = float(data.get('enrollment_fee', 0) or 0)
    col_fee     = float(data.get('college_fee', 0) or 0)
    exam_fee    = float(data.get('exam_fee', 0) or 0)
    imp_fee     = float(data.get('improvement_fee', 0) or 0)
    other_fee   = float(data.get('other_fee', 0) or 0)
    total_fee   = reg_fee + enr_fee + col_fee + exam_fee + imp_fee + other_fee
    other_desc  = data.get('other_fee_desc', '').strip()

    # Check if already assigned
    existing = conn.execute(
        "SELECT id FROM fee_assignments WHERE student_id = ?", (student_id,)
    ).fetchone()

    try:
        if existing:
            conn.execute("""
                UPDATE fee_assignments SET
                    registration_fee=?, enrollment_fee=?, college_fee=?,
                    exam_fee=?, improvement_fee=?, other_fee=?, other_fee_desc=?,
                    total_fee=?, updated_at=datetime('now','localtime')
                WHERE student_id=?
            """, (reg_fee, enr_fee, col_fee, exam_fee, imp_fee, other_fee,
                  other_desc, total_fee, student_id))
            msg = "Fee structure updated successfully."
        else:
            conn.execute("""
                INSERT INTO fee_assignments
                    (student_id, registration_fee, enrollment_fee, college_fee,
                     exam_fee, improvement_fee, other_fee, other_fee_desc, total_fee)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (student_id, reg_fee, enr_fee, col_fee, exam_fee, imp_fee,
                  other_fee, other_desc, total_fee))
            msg = "Fee assigned successfully."

        conn.commit()
        conn.close()
        return True, msg, total_fee
    except Exception as e:
        conn.close()
        return False, f"Fee assignment failed: {str(e)}", 0


def get_fee_assignment(student_id):
    """Get the fee assignment record for a student."""
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM fee_assignments WHERE student_id = ?", (student_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ─── FEE COLLECTION ────────────────────────────────────────────────────────────

def collect_fee(student_id, amount, payment_method, remarks, collected_by='Admin'):
    """Record a fee payment. Returns (success, message, receipt_number)."""
    conn = get_db()

    # Validate: student must have a fee assignment
    assignment = conn.execute(
        "SELECT total_fee FROM fee_assignments WHERE student_id = ?", (student_id,)
    ).fetchone()
    if not assignment:
        conn.close()
        return False, "No fee has been assigned to this student yet.", None

    amount = float(amount)
    if amount <= 0:
        conn.close()
        return False, "Payment amount must be greater than zero.", None

    # Check remaining balance
    total_paid = conn.execute(
        "SELECT COALESCE(SUM(amount_paid),0) FROM fee_collections WHERE student_id=?",
        (student_id,)
    ).fetchone()[0]

    remaining = assignment['total_fee'] - total_paid
    if amount > remaining + 0.01:  # small float tolerance
        conn.close()
        return False, f"Amount exceeds remaining balance of PKR {remaining:,.2f}.", None

    receipt_number = generate_receipt_number()

    try:
        conn.execute("""
            INSERT INTO fee_collections
                (student_id, amount_paid, payment_method, receipt_number, remarks, collected_by)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (student_id, amount, payment_method, receipt_number, remarks, collected_by))
        conn.commit()
        conn.close()
        return True, "Fee collected successfully.", receipt_number
    except Exception as e:
        conn.close()
        return False, f"Collection failed: {str(e)}", None


def get_student_transactions(student_id):
    """Get full payment history for a student."""
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM fee_collections
        WHERE student_id = ?
        ORDER BY collected_at DESC
    """, (student_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_receipt_data(receipt_number):
    """Get full receipt data for printing."""
    conn = get_db()
    row = conn.execute("""
        SELECT fc.*, s.full_name, s.roll_number, s.class_name, s.faculty, s.session,
               s.father_name, s.contact_number,
               fa.total_fee,
               (SELECT COALESCE(SUM(fc2.amount_paid),0) FROM fee_collections fc2
                WHERE fc2.student_id = fc.student_id
                AND fc2.collected_at <= fc.collected_at) AS cumulative_paid
        FROM fee_collections fc
        JOIN students s ON s.id = fc.student_id
        LEFT JOIN fee_assignments fa ON fa.student_id = fc.student_id
        WHERE fc.receipt_number = ?
    """, (receipt_number,)).fetchone()
    conn.close()
    if row:
        d = dict(row)
        d['remaining_after'] = d['total_fee'] - d['cumulative_paid']
        return d
    return None


# ─── REPORTS ──────────────────────────────────────────────────────────────────

def get_report_data(filters=None):
    """Generate comprehensive fee report with filters."""
    conn = get_db()
    query = """
        SELECT
            s.id, s.roll_number, s.full_name, s.father_name,
            s.class_name, s.faculty, s.session, s.contact_number,
            COALESCE(fa.registration_fee, 0) AS registration_fee,
            COALESCE(fa.enrollment_fee, 0)   AS enrollment_fee,
            COALESCE(fa.college_fee, 0)      AS college_fee,
            COALESCE(fa.exam_fee, 0)         AS exam_fee,
            COALESCE(fa.improvement_fee, 0)  AS improvement_fee,
            COALESCE(fa.other_fee, 0)        AS other_fee,
            COALESCE(fa.total_fee, 0)        AS total_fee,
            COALESCE((SELECT SUM(fc.amount_paid) FROM fee_collections fc WHERE fc.student_id = s.id), 0) AS total_paid
        FROM students s
        LEFT JOIN fee_assignments fa ON fa.student_id = s.id
        WHERE s.status = 'Active'
    """
    params = []

    if filters:
        if filters.get('class_name'):
            query += " AND s.class_name = ?"
            params.append(filters['class_name'])
        if filters.get('faculty'):
            query += " AND s.faculty = ?"
            params.append(filters['faculty'])
        if filters.get('session'):
            query += " AND s.session = ?"
            params.append(filters['session'])
        if filters.get('student_id'):
            query += " AND s.id = ?"
            params.append(filters['student_id'])

    query += " ORDER BY s.class_name, s.faculty, s.full_name"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    results = []
    for r in rows:
        d = dict(r)
        d['remaining_fee'] = d['total_fee'] - d['total_paid']
        d['payment_status'] = (
            'Fully Paid' if d['remaining_fee'] <= 0
            else ('Partially Paid' if d['total_paid'] > 0 else 'Unpaid')
        )
        results.append(d)
    return results


def get_all_transactions(filters=None):
    """Get all transactions for reporting."""
    conn = get_db()
    query = """
        SELECT fc.*, s.full_name, s.roll_number, s.class_name, s.faculty, s.session
        FROM fee_collections fc
        JOIN students s ON s.id = fc.student_id
        WHERE 1=1
    """
    params = []
    if filters:
        if filters.get('class_name'):
            query += " AND s.class_name = ?"
            params.append(filters['class_name'])
        if filters.get('faculty'):
            query += " AND s.faculty = ?"
            params.append(filters['faculty'])
        if filters.get('session'):
            query += " AND s.session = ?"
            params.append(filters['session'])
        if filters.get('date_from'):
            query += " AND DATE(fc.collected_at) >= ?"
            params.append(filters['date_from'])
        if filters.get('date_to'):
            query += " AND DATE(fc.collected_at) <= ?"
            params.append(filters['date_to'])

    query += " ORDER BY fc.collected_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_sessions():
    """Get all academic sessions."""
    conn = get_db()
    rows = conn.execute(
        "SELECT session FROM academic_sessions ORDER BY session DESC"
    ).fetchall()
    conn.close()
    return [r['session'] for r in rows]
