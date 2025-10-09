from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_mail import Mail, Message
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# SQLite DB inside instance folder
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'clinic.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Ensure instance folder exists
os.makedirs(app.instance_path, exist_ok=True)

db = SQLAlchemy(app)

# -------------------- Flask-Login --------------------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# -------------------- Flask-Mail --------------------
app.config["MAIL_SERVER"] = 'smtp.gmail.com'
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = 'rajagokilavivek@gmail.com'  # 👈 Replace with your Gmail
app.config["MAIL_PASSWORD"] = 'ceze qnzz feid zqpx'      # 👈 Gmail App Password (not normal password)
app.config["MAIL_DEFAULT_SENDER"] = 'Clinic <rajagokilavivek@gmail.com>'
mail = Mail(app)

# -------------------- Database Models --------------------
class Doctor(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    patient_email = db.Column(db.String(120), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    appointment_time = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default="Pending")

# -------------------- Flask-Login Loader --------------------
@login_manager.user_loader
def load_user(user_id):
    return Doctor.query.get(int(user_id))

# -------------------- Routes --------------------
@app.route("/")
def index():
    doctors = Doctor.query.all()
    return render_template("index.html", doctors=doctors)

@app.route("/book/<int:doctor_id>", methods=["GET", "POST"])
def book_appointment(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    if request.method == "POST":
        patient_name = request.form["name"]
        patient_email = request.form["email"]
        appointment_time = request.form["time"]

        # Save appointment
        appt = Appointment(
            patient_name=patient_name,
            patient_email=patient_email,
            doctor_id=doctor.id,
            appointment_time=appointment_time
        )
        db.session.add(appt)
        db.session.commit()

        # Send confirmation email immediately
        try:
            msg = Message(
                "Appointment Confirmation",
                recipients=[patient_email]
            )
            msg.body = (
                f"Hello {patient_name},\n\n"
                f"Your appointment with Dr. {doctor.name} "
                f"({doctor.specialization}) is confirmed for {appointment_time}.\n\n"
                f"Thank you!"
            )
            mail.send(msg)
            flash("Appointment booked successfully! A confirmation email has been sent.", "success")
        except Exception as e:
            flash(f"Appointment booked, but email failed to send: {str(e)}", "warning")

        return redirect(url_for("index"))

    return render_template("book.html", doctor=doctor)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        doctor = Doctor.query.filter_by(username=username, password=password).first()
        if doctor:
            login_user(doctor)
            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully", "info")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    appointments = Appointment.query.filter_by(doctor_id=current_user.id).all()
    return render_template("dashboard.html", appointments=appointments, doctor=current_user)

# -------------------- Email Reminder Function --------------------
def send_reminders():
    with app.app_context():
        now = datetime.now()
        tomorrow = now + timedelta(days=1)
        appointments = Appointment.query.all()
        for appt in appointments:
            try:
                appt_time = datetime.strptime(appt.appointment_time, "%Y-%m-%d %H:%M")
            except:
                continue
            if tomorrow.date() == appt_time.date():
                doctor = Doctor.query.get(appt.doctor_id)
                msg = Message(
                    "Appointment Reminder",
                    recipients=[appt.patient_email]
                )
                msg.body = (
                    f"Hello {appt.patient_name},\n\n"
                    f"This is a reminder for your appointment with Dr. {doctor.name} "
                    f"({doctor.specialization}) on {appt.appointment_time}.\n\nThank you."
                )
                mail.send(msg)
                print(f"Reminder sent to {appt.patient_email}")

# -------------------- Scheduler --------------------
scheduler = BackgroundScheduler()
scheduler.add_job(func=send_reminders, trigger="interval", hours=1)
scheduler.start()

# -------------------- Initialize DB --------------------
def create_tables():
    db.create_all()
    if not Doctor.query.first():
        doctors = [
            Doctor(name="Dr. Alice Smith", specialization="Dentist", username="alice", password="alice123"),
            Doctor(name="Dr. Bob Johnson", specialization="Cardiologist", username="bob", password="bob123"),
            Doctor(name="Dr. Arjun Raghavan", specialization="Cardiologist", username="arjun", password="arjun123"),
            Doctor(name="Dr. Kavya Menon", specialization="Dentist", username="kavya", password="kavya123"),
            Doctor(name="Dr. Suresh Iyer", specialization="Neurologist", username="suresh", password="suresh123"),
            Doctor(name="Dr. Priya Nair", specialization="Pediatrician", username="priya", password="priya123"),
            Doctor(name="Dr. Ramesh Kumar", specialization="Orthopedic", username="ramesh", password="ramesh123"),
        ]
        db.session.bulk_save_objects(doctors)
        db.session.commit()

# -------------------- Main --------------------
if __name__ == "__main__":
    with app.app_context():
        create_tables()
    app.run(debug=True, port=5001, use_reloader=False)
