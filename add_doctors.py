from app import app, db, Doctor, create_tables

with app.app_context():
    # Ensure tables exist
    create_tables()

    # Existing usernames
    existing_usernames = [d.username for d in Doctor.query.all()]

    # New doctors to add
    new_doctors = [
        {"name": "Dr. Arjun Raghavan", "specialization": "Cardiologist", "username": "arjun", "password": "arjun123"},
        {"name": "Dr. Kavya Menon", "specialization": "Dentist", "username": "kavya", "password": "kavya123"},
        {"name": "Dr. Suresh Iyer", "specialization": "Neurologist", "username": "suresh", "password": "suresh123"},
        {"name": "Dr. Priya Nair", "specialization": "Pediatrician", "username": "priya", "password": "priya123"},
        {"name": "Dr. Ramesh Kumar", "specialization": "Orthopedic", "username": "ramesh", "password": "ramesh123"},
    ]

    # Add missing doctors
    for doc in new_doctors:
        if doc["username"] not in existing_usernames:
            db.session.add(Doctor(**doc))

    db.session.commit()

    # Print all doctors
    print("Doctors in DB:")
    for d in Doctor.query.all():
        print(d.id, d.name, d.username)
