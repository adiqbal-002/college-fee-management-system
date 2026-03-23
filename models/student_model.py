"""
Student Model — All student-related database operations.
"""

from database import get_db, generate_roll_number


def get_all_students(filters=None):
    """Fetch all students with optional filters. Returns list of dicts."""
    conn = get_db()
    query = """
        SELECT s.*,
               COALESCE(fa.total_fee, 0) AS total_fee,
               COALESCE((SELECT SUM(fc.amount_paid) FROM fee_collections fc WHERE fc.student_id = s.id), 0) AS total_paid,
               COALESCE(fa.total_fee, 0) - COALESCE((SELECT SUM(fc.amount_paid) FROM fee_collections fc WHERE fc.student_id = s.id), 0) AS remaining_fee
        FROM students s
        LEFT JOIN fee_assignments fa ON fa.student_id = s.id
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
        if filters.get('search'):
            query += " AND (s.full_name LIKE ? OR s.roll_number LIKE ? OR s.father_name LIKE ? OR s.contact_number LIKE ?)"
            term = f"%{filters['search']}%"
            params.extend([term, term, term, term])
        if filters.get('status'):
            query += " AND s.status = ?"
            params.append(filters['status'])

    query += " ORDER BY s.created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_student_by_id(student_id):
    """Fetch a single student by ID with fee summary."""
    conn = get_db()
    row = conn.execute("""
        SELECT s.*,
               COALESCE(fa.total_fee, 0) AS total_fee,
               COALESCE(fa.registration_fee, 0) AS registration_fee,
               COALESCE(fa.enrollment_fee, 0) AS enrollment_fee,
               COALESCE(fa.college_fee, 0) AS college_fee,
               COALESCE(fa.exam_fee, 0) AS exam_fee,
               COALESCE(fa.improvement_fee, 0) AS improvement_fee,
               COALESCE(fa.other_fee, 0) AS other_fee,
               fa.other_fee_desc,
               fa.id AS fee_assignment_id,
               COALESCE((SELECT SUM(fc.amount_paid) FROM fee_collections fc WHERE fc.student_id = s.id), 0) AS total_paid
        FROM students s
        LEFT JOIN fee_assignments fa ON fa.student_id = s.id
        WHERE s.id = ?
    """, (student_id,)).fetchone()
    conn.close()
    if row:
        d = dict(row)
        d['remaining_fee'] = d['total_fee'] - d['total_paid']
        return d
    return None


def create_student(data):
    """Insert a new student record. Returns (success, message, student_id)."""
    conn = get_db()

    # Check for duplicate contact number in same session
    existing = conn.execute(
        "SELECT id FROM students WHERE contact_number = ? AND session = ?",
        (data['contact_number'], data['session'])
    ).fetchone()
    if existing:
        conn.close()
        return False, "A student with this contact number already exists in this session.", None

    roll_number = generate_roll_number(data['class_name'], data['faculty'], data['session'])

    try:
        cursor = conn.execute("""
            INSERT INTO students
                (roll_number, full_name, father_name, gender, contact_number,
                 whatsapp_number, address, class_name, faculty, session)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            roll_number,
            data['full_name'].strip().title(),
            data['father_name'].strip().title(),
            data['gender'],
            data['contact_number'].strip(),
            data.get('whatsapp_number', '').strip(),
            data.get('address', '').strip(),
            data['class_name'],
            data['faculty'],
            data['session']
        ))
        conn.commit()
        student_id = cursor.lastrowid
        conn.close()
        return True, f"Student registered successfully with Roll No: {roll_number}", student_id
    except Exception as e:
        conn.close()
        return False, f"Database error: {str(e)}", None


def update_student(student_id, data):
    """Update student personal information."""
    conn = get_db()
    try:
        conn.execute("""
            UPDATE students SET
                full_name = ?, father_name = ?, gender = ?, contact_number = ?,
                whatsapp_number = ?, address = ?, class_name = ?, faculty = ?,
                session = ?, status = ?, updated_at = datetime('now','localtime')
            WHERE id = ?
        """, (
            data['full_name'].strip().title(),
            data['father_name'].strip().title(),
            data['gender'],
            data['contact_number'].strip(),
            data.get('whatsapp_number', '').strip(),
            data.get('address', '').strip(),
            data['class_name'],
            data['faculty'],
            data['session'],
            data.get('status', 'Active'),
            student_id
        ))
        conn.commit()
        conn.close()
        return True, "Student information updated successfully."
    except Exception as e:
        conn.close()
        return False, f"Update failed: {str(e)}"


def delete_student(student_id):
    """Delete student and all related records (CASCADE)."""
    conn = get_db()
    try:
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        conn.close()
        return True, "Student deleted successfully."
    except Exception as e:
        conn.close()
        return False, f"Delete failed: {str(e)}"


def get_dashboard_stats():
    """Aggregate stats for the dashboard."""
    conn = get_db()
    stats = {}

    stats['total_students'] = conn.execute(
        "SELECT COUNT(*) FROM students WHERE status = 'Active'"
    ).fetchone()[0]

    stats['total_assigned'] = conn.execute(
        "SELECT COALESCE(SUM(total_fee), 0) FROM fee_assignments fa "
        "JOIN students s ON s.id = fa.student_id WHERE s.status = 'Active'"
    ).fetchone()[0]

    stats['total_collected'] = conn.execute(
        "SELECT COALESCE(SUM(amount_paid), 0) FROM fee_collections fc "
        "JOIN students s ON s.id = fc.student_id WHERE s.status = 'Active'"
    ).fetchone()[0]

    stats['total_remaining'] = stats['total_assigned'] - stats['total_collected']

    # Recent transactions
    stats['recent_transactions'] = [dict(r) for r in conn.execute("""
        SELECT fc.*, s.full_name, s.roll_number, s.class_name, s.faculty
        FROM fee_collections fc
        JOIN students s ON s.id = fc.student_id
        ORDER BY fc.collected_at DESC LIMIT 5
    """).fetchall()]

    # Class distribution
    stats['class_dist'] = [dict(r) for r in conn.execute("""
        SELECT class_name, COUNT(*) as count FROM students
        WHERE status='Active' GROUP BY class_name
    """).fetchall()]

    # Faculty distribution
    stats['faculty_dist'] = [dict(r) for r in conn.execute("""
        SELECT faculty, COUNT(*) as count FROM students
        WHERE status='Active' GROUP BY faculty
    """).fetchall()]

    conn.close()
    return stats
