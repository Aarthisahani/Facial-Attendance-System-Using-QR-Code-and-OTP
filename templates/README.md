# 🔐 Facial Attendance System

A secure, multi-factor attendance management system using **Facial Recognition + QR Code + OTP** built with **Python, Flask, OpenCV, and SQLite**.

---

## 🛡️ Authentication Flow

```
User → [QR Scan] → [OTP Verify] → [Face Recognition] → [Attendance Marked]
```

Three independent verification layers eliminate proxy attendance:
1. **QR Code** — Unique identity token per user
2. **OTP** — Time-limited 6-digit one-time password
3. **Face Recognition** — LBPH biometric verification via OpenCV

---

## 📁 Project Structure

```
facial_attendance_system/
├── app.py                  # Flask routes & API endpoints
├── database.py             # SQLite database operations
├── face_module.py          # OpenCV LBPH face recognition
├── qr_module.py            # QR code generation & parsing
├── otp_module.py           # OTP generation & verification
├── requirements.txt        # Python dependencies
│
├── templates/
│   ├── base.html           # Base template (navbar, layout)
│   ├── index.html          # Dashboard
│   ├── register.html       # User registration + face capture
│   ├── attendance.html     # 3-step attendance marking
│   └── admin.html          # Admin panel & records
│
├── static/
│   ├── css/style.css       # Cyberpunk dark UI styles
│   └── js/app.js           # Frontend utilities
│
└── data/                   # Auto-created on first run
    ├── faces/              # Captured face images per user
    ├── qr_codes/           # Generated QR images
    ├── trainer/            # Trained LBPH model files
    └── attendance.db       # SQLite database
```

---

## ⚙️ Installation

### 1. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> ⚠️ If `opencv-contrib-python` fails, ensure you don't have `opencv-python` installed alongside it:
> ```bash
> pip uninstall opencv-python opencv-contrib-python
> pip install opencv-contrib-python==4.8.1.78
> ```

### 3. Run the Application

```bash
python app.py
```

Visit: **http://127.0.0.1:5000**

---

## 🚀 Usage Guide

### Registering a User

1. Go to **Register** page
2. Fill in: Name, Employee ID, Email, Phone, Department
3. Click **Start Camera** — allow browser webcam access
4. Click **Auto Capture** — system captures 20 face samples
5. Face the camera clearly, try slight angle variations
6. Click **Register & Generate QR**
7. **Download and save the QR Code** — needed for attendance

### Marking Attendance

1. Go to **Attendance** page
2. **Step 1 — QR Scan**: Enter Employee ID or paste QR token data
3. **Step 2 — OTP**: Enter the 6-digit OTP shown (dev mode shows OTP on screen)
4. **Step 3 — Face Scan**: Click Scan Face; look directly at camera
5. Attendance is marked with timestamp and status

### Admin Panel

- View all attendance records with filters (date, name, department)
- Search by employee name or ID
- Export to CSV
- View/download QR codes for any registered user

---

## 🔧 Configuration

### Production OTP (Email/SMS)

In `app.py`, find the `api_send_otp` route and replace the demo print with:

```python
# Email (SMTP)
import smtplib
from email.mime.text import MIMEText

def send_otp_email(to_email, otp):
    msg = MIMEText(f"Your attendance OTP is: {otp}\nValid for 5 minutes.")
    msg['Subject'] = 'Attendance OTP'
    msg['From'] = 'your@email.com'
    msg['To'] = to_email
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
        server.login('your@email.com', 'app_password')
        server.send_message(msg)
```

### Attendance Time Rules

In `app.py`, `mark_attendance` route:
```python
# Customize as needed
status = 'Present' if hour < 9 else 'Late'
```

---

## 🧠 Face Recognition Details

- **Algorithm**: LBPH (Local Binary Pattern Histogram)
- **Detector**: Haar Cascade frontal face classifier
- **Preprocessing**: Histogram equalization + resize to 200×200
- **Threshold**: Distance < 75 = match (lower = better match)
- **Confidence**: `max(0, 100 - lbph_distance)%`
- **Min samples**: 5 face images required (20 recommended for accuracy)

---

## 📊 Database Schema

### `users` table
| Column | Type | Description |
|--------|------|-------------|
| id | TEXT | UUID (8 chars) |
| name | TEXT | Full name |
| email | TEXT | Unique email |
| phone | TEXT | Phone number |
| employee_id | TEXT | Unique emp ID |
| department | TEXT | Department |
| qr_token | TEXT | QR identity token |
| created_at | TIMESTAMP | Registration time |

### `attendance` table
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Auto increment |
| user_id | TEXT | FK → users.id |
| date | TEXT | YYYY-MM-DD |
| time | TEXT | HH:MM:SS |
| status | TEXT | Present / Late |
| verification_method | TEXT | QR+OTP+FACE |

---

## 🔒 Security Notes

- OTP expires after **5 minutes**
- Each OTP is **single-use** (invalidated after verification)
- Attendance can only be marked **once per day** per user
- Face recognition uses **user-specific** label matching
- QR tokens are **SHA-256 hashed** unique per user

---

## 🛠 Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.10+, Flask 3.0 |
| Face Recognition | OpenCV 4.8, LBPH Recognizer |
| Face Detection | Haar Cascade Classifier |
| QR Code | qrcode library (PIL) |
| OTP | pyotp + random |
| Database | SQLite (via sqlite3) |
| Frontend | Vanilla JS, HTML5, CSS3 |
| Camera | WebRTC getUserMedia API |

---

## 📝 License

MIT License — Free for personal and commercial use.
