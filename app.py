from flask import Flask, render_template, request, redirect, session, url_for, send_from_directory
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid

app = Flask(__name__)
app.secret_key = "CEP_secret_key"

# ✅ Upload folder setup (ONLY ONCE)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory('uploads', filename)

# ✅ Database connection
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="CEP",
        password="1234",
        database="CEP_Management",
        auth_plugin="mysql_native_password"
    )

# =========================
# HOME
# =========================
@app.route("/")
def home():
    return render_template("login.html")

# =========================
# LOGIN
# =========================
@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session["email"] = user["email"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/admindashboard")
            else:
                return redirect("/userdashboard")
        else:
            return "Invalid email or password"

    return render_template("login.html")

# =========================
# REGISTER
# =========================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        db = get_connection()
        cursor = db.cursor()

        # 🔐 Hash password
        password = generate_password_hash(request.form['Password'])

        # ❗ Check duplicate email
        cursor.execute("SELECT * FROM users WHERE email=%s", (request.form['Email'],))
        if cursor.fetchone():
            return "Email already registered"

        # =========================
        # USERS TABLE
        # =========================
        cursor.execute("""
            INSERT INTO users (email, password, role)
            VALUES (%s, %s, %s)
        """, (
            request.form['Email'],
            password,
            'student'
        ))

        user_id = cursor.lastrowid

        # =========================
        # STUDENTS TABLE
        # =========================
        cursor.execute("""
            INSERT INTO students (
                user_id,
                first_name, middle_name, last_name,
                phone, dob, gender, address,
                father_name, father_phone,
                mother_name, mother_phone,
                nationality,
                school10, board10, year10, cgpa10,
                school12, board12, year12, cgpa12,
                course, prn, graduation_year
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            request.form['FirstName'],
            request.form['MiddleName'],
            request.form['LastName'],
            request.form['Phone'],
            request.form['DateOfBirth'],
            request.form['gender'],
            request.form['Address'],
            request.form['FatherName'],
            request.form['FatherPhone'],
            request.form['MotherName'],
            request.form['MotherPhone'],
            request.form['Nationality'],

            # 10th
            request.form['School10'],
            request.form['Board10'],
            request.form['Year10'],
            request.form['CGPA10'],

            # 12th
            request.form['School12'],
            request.form['Board12'],
            request.form['Year12'],
            request.form['CGPA12'],

            # Course
            request.form['Course'],
            request.form['PRN'],
            request.form['GraduationYear']
        ))

        student_id = cursor.lastrowid

        db.commit()
        cursor.close()
        db.close()

        # ✅ Store student_id in session
        session['student_id'] = student_id

        return redirect(url_for('upload_documents'))

    return render_template('register.html')

# =========================
# UPLOAD DOCUMENTS
# =========================
@app.route('/upload_documents', methods=['GET', 'POST'])
def upload_documents():

    student_id = session.get('student_id')

    # ❗ Safety check
    if not student_id:
        return redirect('/login')

    if request.method == 'POST':

        conn = get_connection()
        cursor = conn.cursor()

        def save_file(field_name):
            file = request.files.get(field_name)
            if file and file.filename != "":
                
                # ✅ Unique filename (IMPORTANT)
                filename = str(uuid.uuid4()) + "_" + file.filename
                path = os.path.join(UPLOAD_FOLDER, filename)

                file.save(path)

                cursor.execute("""
                    INSERT INTO documents (student_id, doc_type, file_path)
                    VALUES (%s, %s, %s)
                """, (student_id, field_name, path))

        # Save all documents
        save_file("citizenship")
        save_file("passport")
        save_file("election_card")
        save_file("national_id")
        save_file("passport_photo")
        save_file("marksheet_10")
        save_file("marksheet_12")
        save_file("transcript")
        save_file("migration_certificate")

        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/userdashboard")

    return render_template("upload_documents.html")


@app.route("/userdashboard")
def userdashboard():

    email = session.get("email")

    # ❗ If not logged in → redirect
    if not email:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # 🔥 Get user + student data
    cursor.execute("""
        SELECT 
            u.email,
            s.first_name,
            s.phone,
            s.dob,
            s.address
        FROM users u
        JOIN students s ON u.user_id = s.user_id
        WHERE u.email = %s
    """, (email,))

    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template("userdashboard.html", user=user)

@app.route("/admindashboard")
def admindashboard():
    return "Admin Dashboard Working ✅" 


@app.route("/profile")
def profile():

    email = session.get("email")

    if not email:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            u.email,
            s.first_name, s.middle_name, s.last_name,
            s.phone, s.dob, s.gender, s.address,
            s.father_name, s.father_phone,
            s.mother_name, s.mother_phone,
            s.school10, s.board10, s.year10, s.cgpa10,
            s.school12, s.board12, s.year12, s.cgpa12,
            s.course, s.prn, s.graduation_year
        FROM users u
        JOIN students s ON u.user_id = s.user_id
        WHERE u.email = %s
    """, (email,))

    user = cursor.fetchone()

    # documents
    cursor.execute("""
        SELECT * FROM documents WHERE student_id = (
            SELECT student_id FROM students WHERE user_id = (
                SELECT user_id FROM users WHERE email=%s
            )
        )
    """, (email,))

    documents = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("profile.html", user=user, documents=documents)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)