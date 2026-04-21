import sqlite3
import os
from datetime import datetime

class Database:
    def __init__(self, db_path='data/attendance.db'):
        self.db_path = db_path
        os.makedirs('data', exist_ok=True)

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            phone TEXT, employee_id TEXT UNIQUE, department TEXT, qr_token TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        c.execute('''CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL,
            date TEXT NOT NULL, time TEXT NOT NULL, status TEXT DEFAULT 'Present',
            verification_method TEXT DEFAULT 'QR+OTP+FACE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id))''')
        conn.commit()
        conn.close()

    def add_user(self, user_id, name, email, phone, employee_id, department, qr_token):
        conn = self.get_connection()
        conn.cursor().execute('INSERT INTO users (id,name,email,phone,employee_id,department,qr_token) VALUES (?,?,?,?,?,?,?)',
            (user_id, name, email, phone, employee_id, department, qr_token))
        conn.commit()
        conn.close()

    def get_user(self, user_id):
        conn = self.get_connection()
        row = conn.cursor().execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_user_by_qr(self, qr_token):
        conn = self.get_connection()
        row = conn.cursor().execute('SELECT * FROM users WHERE qr_token=?', (qr_token,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_user_by_employee_id(self, emp_id):
        conn = self.get_connection()
        row = conn.cursor().execute('SELECT * FROM users WHERE employee_id=?', (emp_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_all_users(self):
        conn = self.get_connection()
        rows = conn.cursor().execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def check_attendance(self, user_id, date):
        conn = self.get_connection()
        row = conn.cursor().execute('SELECT * FROM attendance WHERE user_id=? AND date=?', (user_id, date)).fetchone()
        conn.close()
        return dict(row) if row else None

    def mark_attendance(self, user_id, date, time_str, status):
        conn = self.get_connection()
        conn.cursor().execute('INSERT INTO attendance (user_id,date,time,status) VALUES (?,?,?,?)', (user_id, date, time_str, status))
        conn.commit()
        conn.close()

    def get_all_attendance(self, limit=50):
        conn = self.get_connection()
        rows = conn.cursor().execute('''SELECT a.*, u.name, u.email, u.employee_id, u.department
            FROM attendance a JOIN users u ON a.user_id=u.id ORDER BY a.created_at DESC LIMIT ?''', (limit,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_filtered_records(self, date_filter='', user_filter='', dept_filter=''):
        conn = self.get_connection()
        q = '''SELECT a.*, u.name, u.email, u.employee_id, u.department
               FROM attendance a JOIN users u ON a.user_id=u.id WHERE 1=1'''
        params = []
        if date_filter:
            q += ' AND a.date=?'; params.append(date_filter)
        if user_filter:
            q += ' AND (u.name LIKE ? OR u.employee_id LIKE ?)'; params += [f'%{user_filter}%']*2
        if dept_filter:
            q += ' AND u.department=?'; params.append(dept_filter)
        q += ' ORDER BY a.created_at DESC'
        rows = conn.cursor().execute(q, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_stats(self):
        conn = self.get_connection()
        c = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        total_users = c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        today_att = c.execute('SELECT COUNT(*) FROM attendance WHERE date=?', (today,)).fetchone()[0]
        total_att = c.execute('SELECT COUNT(*) FROM attendance').fetchone()[0]
        conn.close()
        return {'total_users': total_users, 'today_attendance': today_att, 'total_records': total_att, 'dept_stats': []}

    def get_departments(self):
        conn = self.get_connection()
        rows = conn.cursor().execute('SELECT DISTINCT department FROM users WHERE department IS NOT NULL').fetchall()
        conn.close()
        return [r[0] for r in rows]