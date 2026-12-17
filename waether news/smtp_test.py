
import smtplib
import os

sender = os.getenv("GMAIL_ADDRESS")
password = os.getenv("GMAIL_APP_PASSWORD")

try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as smtp:
        smtp.set_debuglevel(1)
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        print("SMTP connection successful!")

        smtp.login(sender, password)

        print("Gmail login successful!")

except Exception as e:
    print("Error:", repr(e))
