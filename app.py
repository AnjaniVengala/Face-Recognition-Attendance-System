import os
import cv2
import numpy as np
import pandas as pd
import face_recognition
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Replace with a strong secret key

DB_PATH = 'information.db'
IMAGE_DIR = 'Training_images'
ATTENDANCE_CSV = 'attendance.csv'

# Ensure image directory exists
os.makedirs(IMAGE_DIR, exist_ok=True)

# Initialize face encodings list
known_face_encodings = []
known_face_metadata = []

def load_known_faces():
    global known_face_encodings, known_face_metadata
    known_face_encodings = []
    known_face_metadata = []
    for filename in os.listdir(IMAGE_DIR):
        if filename.endswith('.jpg'):
            path = os.path.join(IMAGE_DIR, filename)
            img = face_recognition.load_image_file(path)
            encoding = face_recognition.face_encodings(img)
            if encoding:
                known_face_encodings.append(encoding[0])
                reg_no, name = filename.replace('.jpg', '').split('_', 1)
                known_face_metadata.append({"RegisterNo": reg_no, "Name": name})

# Load faces at startup
load_known_faces()

# Database initialization
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS Students (
                        RegisterNo TEXT PRIMARY KEY,
                        Name TEXT NOT NULL,
                        Class TEXT NOT NULL,
                        Section TEXT NOT NULL)''')

        c.execute('''CREATE TABLE IF NOT EXISTS Attendance (
                        RegisterNo TEXT,
                        Name TEXT,
                        Class TEXT,
                        Section TEXT,
                        Time TEXT,
                        Date TEXT)''')

        c.execute('''CREATE TABLE IF NOT EXISTS Admins (
                        username TEXT PRIMARY KEY,
                        password TEXT NOT NULL)''')

init_db()

def attendance_exists(reg_no, date):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT 1 FROM Attendance WHERE RegisterNo=? AND Date=?", (reg_no, date))
        return c.fetchone() is not None

def append_to_csv(record):
    header = ['RegisterNo', 'Name', 'Class', 'Section', 'Time', 'Date']
    if not os.path.exists(ATTENDANCE_CSV):
        pd.DataFrame([record], columns=header).to_csv(ATTENDANCE_CSV, index=False)
    else:
        df = pd.DataFrame([record], columns=header)
        df.to_csv(ATTENDANCE_CSV, mode='a', header=False, index=False)

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if username == 'admin' and password == 'admin123':
            session['admin'] = username
            return redirect(url_for('dashboard'))

        return render_template('login.html', error="Invalid Credentials")

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'admin' not in session:
        return redirect('/')
    return render_template('admin_dashboard.html')

@app.route('/register_student')
def register_student():
    if 'admin' not in session:
        return redirect(url_for('home'))
    return render_template('index.html')

@app.route('/name', methods=['POST'])
def register():
    if 'admin' not in session:
        return redirect(url_for('home'))
    
    name = request.form['name']
    reg_no = request.form['reg_no']
    cls = request.form['class']
    section = request.form['section']

    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM Students WHERE RegisterNo=?", (reg_no,))
        if c.fetchone():
            return "Register Number already exists."

        c.execute("SELECT * FROM Students WHERE Name=? AND Class=? AND Section=?", (name, cls, section))
        if c.fetchone():
            return "Student with these details already exists."

        c.execute("INSERT INTO Students VALUES (?,?,?,?)", (reg_no, name, cls, section))
        conn.commit()

    cam = cv2.VideoCapture(0)
    print("Capturing image... Press 'Space' to capture, 'Esc' to exit.")

    while True:
        ret, frame = cam.read()
        if not ret:
            break
        
        cv2.imshow("Capture Image - Press Space to capture, Esc to exit", frame)
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord(' '):  # Space key to capture
            img_path = os.path.join(IMAGE_DIR, f"{reg_no}_{name}.jpg")
            cv2.imwrite(img_path, frame)
            print(f"Image saved: {img_path}")
            break
        elif key == 27:  # ESC key to exit
            break

    cam.release()
    cv2.destroyAllWindows()
    load_known_faces()
    return render_template('image.html')

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    if 'admin' not in session:
        return redirect(url_for('home'))
    
    cam = cv2.VideoCapture(0)
    print("Attendance mode active. Press 'Esc' to exit.")

    while True:
        ret, frame = cam.read()
        if not ret:
            break
            
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)

            if len(face_distances) > 0:
                best_match_index = np.argmin(face_distances)
                if matches[best_match_index]:
                    reg_no = known_face_metadata[best_match_index]['RegisterNo']
                    name = known_face_metadata[best_match_index]['Name']

                    with sqlite3.connect(DB_PATH) as conn:
                        c = conn.cursor()
                        c.execute("SELECT Class, Section FROM Students WHERE RegisterNo=?", (reg_no,))
                        student = c.fetchone()

                    if student:
                        cls, section = student
                        now = datetime.now()
                        date = now.strftime("%Y-%m-%d")
                        time = now.strftime("%H:%M:%S")

                        if not attendance_exists(reg_no, date):
                            with sqlite3.connect(DB_PATH) as conn:
                                c = conn.cursor()
                                c.execute("INSERT INTO Attendance VALUES (?,?,?,?,?,?)",
                                          (reg_no, name, cls, section, time, date))
                                conn.commit()

                            append_to_csv([reg_no, name, cls, section, time, date])

                        label = f"{reg_no} {name} - Attendance Marked"
                        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                        cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

        cv2.imshow("Attendance - Press Esc to exit", frame)
        if cv2.waitKey(1) == 27:
            break

    cam.release()
    cv2.destroyAllWindows()
    return render_template('first.html')

@app.route('/students_list')
def view_attendance():
    if 'admin' not in session:
        return redirect(url_for('home'))

    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM Students")
        rows = c.fetchall()

    return render_template('students_data.html', rows=rows)


@app.route('/attendance_records')
def attendance_data():
    if 'admin' not in session:
        return redirect('/')

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    student_reg_no = request.args.get('student_reg_no')
    
    # If no dates are provided, default to today's date
    if not start_date or not end_date:
        today = datetime.now().strftime("%Y-%m-%d")
        start_date = today
        end_date = today

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row # This allows us to access columns by name
        c = conn.cursor()
        
        query = "SELECT * FROM Attendance WHERE Date BETWEEN ? AND ?"
        params = [start_date, end_date]

        if student_reg_no:
            query += " AND RegisterNo=?"
            params.append(student_reg_no)

        c.execute(query, params)
        rows = c.fetchall()

    return render_template('attendance_records.html', 
                           rows=rows,
                           start_date=start_date,
                           end_date=end_date,
                           student_reg_no=student_reg_no)


@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True)