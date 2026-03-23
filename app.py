
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps

from database import get_db, init_db
from models.student_model import (
    get_all_students, get_student_by_id, create_student,
    update_student, delete_student, get_dashboard_stats
)
from models.fee_model import (
    assign_fee, get_fee_assignment, collect_fee,
    get_student_transactions, get_receipt_data,
    get_report_data, get_all_transactions, get_sessions
)

# ─── App Configuration ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'cms-secret-key-2025-change-in-production')
app.config['SESSION_PERMANENT'] = False

# Initialize database on startup
with app.app_context():
    init_db()


# ─── Auth Decorator ────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please login to access the admin panel.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ─── AUTHENTICATION ROUTES ─────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'admin_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'admin_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')

        conn = get_db()
        admin = conn.execute(
            "SELECT * FROM admins WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if admin and check_password_hash(admin['password'], password):
            session['admin_id'] = admin['id']
            session['admin_name'] = admin['full_name']
            session['admin_username'] = admin['username']
            flash(f'Welcome back, {admin["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))


@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')
        confirm_pw = request.form.get('confirm_password', '')

        conn = get_db()
        admin = conn.execute(
            "SELECT * FROM admins WHERE id = ?", (session['admin_id'],)
        ).fetchone()

        if not check_password_hash(admin['password'], current_pw):
            flash('Current password is incorrect.', 'danger')
        elif len(new_pw) < 6:
            flash('New password must be at least 6 characters.', 'danger')
        elif new_pw != confirm_pw:
            flash('New passwords do not match.', 'danger')
        else:
            conn.execute(
                "UPDATE admins SET password = ? WHERE id = ?",
                (generate_password_hash(new_pw), session['admin_id'])
            )
            conn.commit()
            flash('Password changed successfully.', 'success')

        conn.close()

    return render_template('change_password.html')


# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    stats = get_dashboard_stats()
    sessions_list = get_sessions()
    return render_template('dashboard.html', stats=stats, sessions=sessions_list)


# ─── STUDENT ROUTES ────────────────────────────────────────────────────────────

@app.route('/students')
@login_required
def students():
    filters = {
        'class_name': request.args.get('class_name'),
        'faculty': request.args.get('faculty'),
        'session': request.args.get('session'),
        'search': request.args.get('search'),
        'status': request.args.get('status', 'Active'),
    }
    # Remove empty filters
    filters = {k: v for k, v in filters.items() if v}
    all_students = get_all_students(filters)
    sessions_list = get_sessions()
    return render_template('students.html',
                           students=all_students,
                           filters=filters,
                           sessions=sessions_list,
                           total=len(all_students))


@app.route('/students/add', methods=['GET', 'POST'])
@login_required
def add_student():
    sessions_list = get_sessions()

    if request.method == 'POST':
        data = {
            'full_name': request.form.get('full_name', ''),
            'father_name': request.form.get('father_name', ''),
            'gender': request.form.get('gender', ''),
            'contact_number': request.form.get('contact_number', ''),
            'whatsapp_number': request.form.get('whatsapp_number', ''),
            'address': request.form.get('address', ''),
            'class_name': request.form.get('class_name', ''),
            'faculty': request.form.get('faculty', ''),
            'session': request.form.get('session', ''),
        }

        # Basic validation
        required = ['full_name', 'father_name', 'gender', 'contact_number',
                    'class_name', 'faculty', 'session']
        missing = [f for f in required if not data.get(f)]
        if missing:
            flash(f'Please fill in all required fields: {", ".join(missing)}', 'danger')
            return render_template('add_student.html', sessions=sessions_list, data=data)

        success, message, student_id = create_student(data)
        if success:
            flash(message, 'success')
            if request.form.get('assign_fee'):
                return redirect(url_for('assign_fee_route', student_id=student_id))
            return redirect(url_for('students'))
        else:
            flash(message, 'danger')
            return render_template('add_student.html', sessions=sessions_list, data=data)

    return render_template('add_student.html', sessions=sessions_list, data={})


@app.route('/students/<int:student_id>')
@login_required
def view_student(student_id):
    student = get_student_by_id(student_id)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('students'))
    transactions = get_student_transactions(student_id)
    return render_template('view_student.html', student=student, transactions=transactions)


@app.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    student = get_student_by_id(student_id)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('students'))

    sessions_list = get_sessions()

    if request.method == 'POST':
        data = {
            'full_name': request.form.get('full_name', ''),
            'father_name': request.form.get('father_name', ''),
            'gender': request.form.get('gender', ''),
            'contact_number': request.form.get('contact_number', ''),
            'whatsapp_number': request.form.get('whatsapp_number', ''),
            'address': request.form.get('address', ''),
            'class_name': request.form.get('class_name', ''),
            'faculty': request.form.get('faculty', ''),
            'session': request.form.get('session', ''),
            'status': request.form.get('status', 'Active'),
        }
        success, message = update_student(student_id, data)
        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('view_student', student_id=student_id))

    return render_template('edit_student.html', student=student, sessions=sessions_list)


@app.route('/students/<int:student_id>/delete', methods=['POST'])
@login_required
def delete_student_route(student_id):
    success, message = delete_student(student_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('students'))


# ─── FEE ASSIGNMENT ROUTES ─────────────────────────────────────────────────────

@app.route('/fee/assign', methods=['GET', 'POST'])
@login_required
def assign_fee_route():
    student_id = request.args.get('student_id') or request.form.get('student_id')
    student = None
    existing_fee = None

    if student_id:
        student = get_student_by_id(int(student_id))
        if not student:
            flash('Student not found.', 'danger')
            return redirect(url_for('students'))
        existing_fee = get_fee_assignment(int(student_id))

    if request.method == 'POST' and student_id:
        success, message, total = assign_fee(int(student_id), request.form)
        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('view_student', student_id=student_id))

    all_students = get_all_students({'status': 'Active'})
    return render_template('assign_fee.html',
                           student=student,
                           existing_fee=existing_fee,
                           all_students=all_students)


# ─── FEE COLLECTION ROUTES ─────────────────────────────────────────────────────

@app.route('/fee/collect', methods=['GET', 'POST'])
@login_required
def collect_fee_route():
    student_id = request.args.get('student_id') or request.form.get('student_id')
    student = None

    if student_id:
        student = get_student_by_id(int(student_id))
        if student and not student.get('fee_assignment_id'):
            flash('No fee has been assigned to this student. Please assign fee first.', 'warning')
            return redirect(url_for('assign_fee_route', student_id=student_id))

    if request.method == 'POST' and student_id:
        amount = request.form.get('amount', 0)
        payment_method = request.form.get('payment_method', 'Cash')
        remarks = request.form.get('remarks', '')

        success, message, receipt_number = collect_fee(
            int(student_id), amount, payment_method, remarks,
            collected_by=session.get('admin_name', 'Admin')
        )
        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('print_receipt', receipt_number=receipt_number))

    all_students = get_all_students({'status': 'Active'})
    return render_template('collect_fee.html',
                           student=student,
                           all_students=all_students)


@app.route('/fee/receipt/<receipt_number>')
@login_required
def print_receipt(receipt_number):
    receipt = get_receipt_data(receipt_number)
    if not receipt:
        flash('Receipt not found.', 'danger')
        return redirect(url_for('dashboard'))
    return render_template('receipt.html', receipt=receipt)


# ─── REPORT ROUTES ─────────────────────────────────────────────────────────────

@app.route('/reports')
@login_required
def reports():
    filters = {
        'class_name': request.args.get('class_name'),
        'faculty': request.args.get('faculty'),
        'session': request.args.get('session'),
        'student_id': request.args.get('student_id'),
    }
    filters = {k: v for k, v in filters.items() if v}

    report_data = get_report_data(filters) if request.args else []
    all_students = get_all_students({'status': 'Active'})
    sessions_list = get_sessions()

    # Summary totals
    summary = {
        'total_students': len(report_data),
        'total_assigned': sum(r['total_fee'] for r in report_data),
        'total_collected': sum(r['total_paid'] for r in report_data),
        'total_remaining': sum(r['remaining_fee'] for r in report_data),
    }

    return render_template('reports.html',
                           report_data=report_data,
                           filters=filters,
                           all_students=all_students,
                           sessions=sessions_list,
                           summary=summary)


@app.route('/reports/transactions')
@login_required
def transaction_report():
    filters = {
        'class_name': request.args.get('class_name'),
        'faculty': request.args.get('faculty'),
        'session': request.args.get('session'),
        'date_from': request.args.get('date_from'),
        'date_to': request.args.get('date_to'),
    }
    filters = {k: v for k, v in filters.items() if v}

    transactions = get_all_transactions(filters) if request.args else []
    sessions_list = get_sessions()
    total_amount = sum(t['amount_paid'] for t in transactions)

    return render_template('transaction_report.html',
                           transactions=transactions,
                           filters=filters,
                           sessions=sessions_list,
                           total_amount=total_amount)


# ─── API ENDPOINTS (for AJAX) ──────────────────────────────────────────────────

@app.route('/api/student/<int:student_id>/fee-summary')
@login_required
def api_student_fee_summary(student_id):
    """Returns live fee summary for a student (used in collect fee form)."""
    student = get_student_by_id(student_id)
    if not student:
        return jsonify({'error': 'Student not found'}), 404
    return jsonify({
        'total_fee': student.get('total_fee', 0),
        'total_paid': student.get('total_paid', 0),
        'remaining_fee': student.get('remaining_fee', 0),
        'has_assignment': student.get('fee_assignment_id') is not None
    })


@app.route('/api/sessions/add', methods=['POST'])
@login_required
def add_session():
    """Add a new academic session."""
    session_name = request.json.get('session', '').strip()
    if not session_name:
        return jsonify({'success': False, 'message': 'Session name required.'})
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO academic_sessions (session) VALUES (?)", (session_name,))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': f'Session {session_name} added.'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': str(e)})


# ─── ERROR HANDLERS ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message='Page Not Found'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', code=500, message='Internal Server Error'), 500


# ─── RUN ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
