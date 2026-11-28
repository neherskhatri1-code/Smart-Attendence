import serial
import requests
import smtplib
import time
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- CONFIGURATION ---
COM_PORT = "COM3"
BAUD = 9600

GOOGLE_URL = "https://script.google.com/macros/s/AKfycbz9z3GxHudhhaqsKp_7sjfX8-BALx0NEYH79WoRAicqWBkHVnE-1F37u1WcgrGdMuZF/exec"

# Gmail SMTP Settings (Test Mode: Sending from and to the same address)
SENDER_EMAIL = "nehers928@gmail.com"
APP_PASSWORD = "qnnx xcne ajyl hpzk"
TEST_PARENT_EMAIL = "nehers928@gmail.com"

# Student lookup for email personalization
STUDENTS = {
    "7AE14801": {"name": "Nehers", "parent_email": TEST_PARENT_EMAIL},
    "6E7EB405": {"name": "Utkarsh", "parent_email": TEST_PARENT_EMAIL},
}


def send_parent_email(student_name, uid, parent_email):
    now = datetime.now()
    date_str = now.strftime("%d/%m/%Y")
    time_str = now.strftime("%I:%M:%S %p")

    subject = f"Attendance Notification - {student_name}"
    body = (
        f"Dear Parent,\n\n"
        f"Your child has successfully arrived at school.\n\n"
        f"Student Name: {student_name}\n"
        f"Card UID: {uid}\n"
        f"Attendance: PRESENT\n"
        f"Date: {date_str}\n"
        f"Time: {time_str}\n\n"
        f"Thank you,\n"
        f"Smart School Attendance System"
    )

    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = parent_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, parent_email, msg.as_string())
        print(f"Email sent successfully to {parent_email} for {student_name}!")
    except Exception as e:
        print(f"Failed to send email: {e}")


print("Starting Smart Attendance Bridge...")
bt = serial.Serial(COM_PORT, BAUD, timeout=1)
time.sleep(2)
print("Connected to Bluetooth serial port. Waiting for RFID scans...")

while True:
    try:
        line = bt.readline().decode("utf-8", errors="ignore").strip()
        if not line:
            continue

        print("Bluetooth:", line)

        # Strip accidental log prefixes before splitting
        cleaned = line.replace("ATTENDANCE SENT:", "").strip()
        parts = cleaned.split(",")
        if len(parts) != 2:
            continue

        uid = parts[0].strip().upper()
        status = parts[1].strip()

        if status != "Present":
            continue

        print("Sending UID to Google Sheets:", uid)

        try:
            response = requests.get(GOOGLE_URL, params={"uid": uid}, timeout=20)
            reply = response.text.strip()
            print("Google Sheets response:", reply)

            # Send email only if attendance was newly recorded today
            if "Attendance saved" in reply:
                student_info = STUDENTS.get(
                    uid, {"name": "Student", "parent_email": TEST_PARENT_EMAIL}
                )
                send_parent_email(
                    student_info["name"],
                    uid,
                    student_info["parent_email"]
                )

        except requests.RequestException as error:
            print("Google Sheets connection error:", error)

    except KeyboardInterrupt:
        print("\nAttendance bridge stopped.")
        bt.close()
        break

    except Exception as error:
        print("Error:", error)