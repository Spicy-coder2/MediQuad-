
from datetime import datetime, timezone
from getpass import getpass
import re

from werkzeug.security import generate_password_hash
from run import app


def create_doctor():
    with app.app_context():
        db = app.extensions["mongo_database"].db

        print("\n--- CREATE NEW DOCTOR ---\n")

        full_name = input("Doctor full name: ").strip()
        specialty = input("Specialty: ").strip()
        username = input("Username: ").strip()
        password = getpass("Password: ")
        confirm_password = getpass("Confirm password: ")

        if not all([full_name, specialty, username, password]):
            print("Error: All fields are required.")
            return

        if password != confirm_password:
            print("Error: Passwords do not match.")
            return

        if len(password) < 12:
            print("Error: Use a password of at least 12 characters.")
            return

        if db.doctors.find_one({"username": username}):
            print("Error: Username already exists.")
            return

        # Generate the next doctor code using the existing format.
        existing_codes = db.doctors.distinct("doctor_code")
        numbers = [
            int(match.group(1))
            for code in existing_codes
            if isinstance(code, str)
            and (match := re.fullmatch(r"DR-(\d+)", code))
        ]

        next_number = max(numbers, default=2040) + 1
        doctor_code = f"DR-{next_number}"

        if db.doctors.find_one({"doctor_code": doctor_code}):
            print("Error: Doctor code already exists.")
            return

        doctor = {
            "doctor_code": doctor_code,
            "username": username,
            "password_hash": generate_password_hash(password),
            "full_name": full_name,
            "specialty": specialty,
            "created_at": datetime.now(timezone.utc),
        }

        db.doctors.insert_one(doctor)

        print("\nDoctor created successfully!")
        print("Doctor ID:", doctor_code)
        print("Username:", username)
        print("Name:", full_name)
        print("Specialty:", specialty)


if __name__ == "__main__":
    create_doctor()
