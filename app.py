import os
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session

from database import Database
from face_module import FaceModule
from qr_module import QRModule
from otp_module import OTPModule

app = Flask(__name__)
app.secret_key = os.urandom(32)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = Database()
face = FaceModule()
qr = QRModule()
otp = OTPModule()

@app.route('/')
def index():
    stats = db.get_stats()
    return render_template('index.html', stats=stats)

@app.route('/register')
def register():
    return render_template('register.html')

@app.route('/attendance')
def attendance():
    return render_template('attendance.html')

@app.route('/admin')
def admin():
    records = db.get_all_attendance(100)
    users = db.get_all_users()
    depts = db.get_departments()
    stats = db.get_stats()
    return render_template('admin.html', records=records, users=users, depts=depts, stats=stats)

@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    phone = data.get('phone', '').strip()
    emp_id = data.get('employee_id', '').strip()
    dept = data.get('department', '').strip()
    face_images = data.get('face_images', [])

    if not all([name, email, emp_id]):
        return jsonify({'success': False, 'message': 'Name, Email, and Employee ID are required.'})
    if len(face_images) < 10:
        return jsonify({'success': False, 'message': f'Need at least 10 face captures, got {len(face_images)}.'})
    if db.get_user_by_employee_id(emp_id):
        return jsonify({'success': False, 'message': f'Employee ID {emp_id} already registered.'})

    user_id = str(uuid.uuid4())[:8].upper()
    result = face.save_face_images(user_id, face_images)
    if not result['success']:
        return jsonify({'success': False, 'message': result['message']})

    face.train_recognizer()
    qr_result = qr.generate_qr(user_id, name, email)
    db.add_user(user_id, name, email, phone, emp_id, dept, qr_result['token'])

    return jsonify({
        'success': True,
        'user_id': user_id,
        'qr_image': qr_result['qr_image'],
        'message': f'✓ {name} registered successfully!'
    })

@app.route('/api/face-preview', methods=['POST'])
def api_face_preview():
    data = request.json
    b64, detected = face.get_face_preview(data.get('image', ''))
    return jsonify({'image': b64, 'detected': detected})

@app.route('/api/verify-qr', methods=['POST'])
def api_verify_qr():
    data = request.json
    qr_data = data.get('qr_data', '').strip()
    user = db.get_user_by_qr(qr_data)
    if not user:
        user = db.get_user_by_employee_id(qr_data)
    if not user:
        return jsonify({'success': False, 'message': 'Invalid QR Code / Employee ID.'})

    today = datetime.now().strftime('%Y-%m-%d')
    if db.check_attendance(user['id'], today):
        return jsonify({'success': False, 'message': f'Attendance already marked for {user["name"]} today!'})

    session['att_user_id'] = user['id']
    session['att_user_name'] = user['name']
    session.pop('otp_verified', None)

    return jsonify({
        'success': True,
        'user_id': user['id'],
        'user_name': user['name'],
        'email': user['email'],
        'department': user.get('department', ''),
        'employee_id': user.get('employee_id', ''),
        'message': f'✓ QR verified for {user["name"]}'
    })

@app.route('/api/send-otp', methods=['POST'])
def api_send_otp():
    data = request.json
    user_id = data.get('user_id', '')
    user = db.get_user(user_id)
    if not user:
        return jsonify({'success': False, 'message': 'User not found.'})

    result = otp.generate_otp(user_id)
    session['otp_token'] = result['token']
    session['otp_user_id'] = user_id

    # SMS bhejo
    phone = user.get('phone', '')
    if phone:
        sms_sent = otp.send_sms(phone, result['otp'])
        if sms_sent:
            return jsonify({
                'success': True,
                'message': f'OTP sent to {phone[:4]}XXXXXX'
            })

    # SMS fail hone pe screen pe dikhao
    print(f"[OTP] User: {user['name']} | OTP: {result['otp']}")
    return jsonify({
        'success': True,
        'demo_otp': result['otp'],
        'message': 'OTP shown below (add phone number for SMS)'
    })

@app.route('/api/verify-otp', methods=['POST'])
def api_verify_otp():
    data = request.json
    entered = data.get('otp', '').strip()
    token = session.get('otp_token', '')

    if not token:
        return jsonify({'success': False, 'message': 'Session expired.'})

    ok, msg = otp.verify_otp(token, entered)
    if ok:
        session['otp_verified'] = True
        session.pop('otp_token', None)
    return jsonify({'success': ok, 'message': msg})

@app.route('/api/verify-face', methods=['POST'])
def api_verify_face():
    if not session.get('otp_verified'):
        return jsonify({'success': False, 'message': 'OTP not verified.'})
    data = request.json
    result = face.verify_face(data.get('user_id', ''), data.get('face_image', ''))
    return jsonify(result)

@app.route('/api/mark-attendance', methods=['POST'])
def api_mark_attendance():
    if not session.get('otp_verified'):
        return jsonify({'success': False, 'message': 'Incomplete verification.'})
    data = request.json
    user_id = data.get('user_id', '')
    user = db.get_user(user_id)
    if not user:
        return jsonify({'success': False, 'message': 'User not found.'})

    now = datetime.now()
    today = now.strftime('%Y-%m-%d')
    if db.check_attendance(user_id, today):
        return jsonify({'success': False, 'message': 'Attendance already marked today!'})

    hour = now.hour
    status = 'Present' if hour < 9 else 'Late'
    db.mark_attendance(user_id, today, now.strftime('%H:%M:%S'), status)

    for k in ['otp_verified', 'otp_token', 'att_user_id', 'att_user_name', 'otp_user_id']:
        session.pop(k, None)

    return jsonify({
        'success': True,
        'message': f'✓ Attendance marked for {user["name"]}!',
        'status': status,
        'time': now.strftime('%I:%M %p'),
        'date': today
    })

@app.route('/api/attendance-records')
def api_records():
    records = db.get_filtered_records(
        request.args.get('date', ''),
        request.args.get('user', ''),
        request.args.get('dept', '')
    )
    return jsonify({'records': records, 'count': len(records)})

@app.route('/api/user-qr/<user_id>')
def api_user_qr(user_id):
    user = db.get_user(user_id)
    if not user:
        return jsonify({'success': False})
    qr_result = qr.generate_qr(user_id, user['name'], user['email'])
    return jsonify({'success': True, 'qr_image': qr_result['qr_image'], 'name': user['name']})

if __name__ == '__main__':
    for d in ['data/faces', 'data/qr_codes', 'data/trainer', 'static/css', 'static/js']:
        os.makedirs(d, exist_ok=True)
    db.init_db()
    print("╔══════════════════════════════════════╗")
    print("║   FACIAL ATTENDANCE SYSTEM v1.0      ║")
    print("║   http://127.0.0.1:5000              ║")
    print("╚══════════════════════════════════════╝")
    app.run(debug=True, port=5000, host='0.0.0.0')