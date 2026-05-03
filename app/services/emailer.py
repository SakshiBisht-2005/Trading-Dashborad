import smtplib
from email.message import EmailMessage

from flask import current_app


def send_verification_email(recipient_email, code):
    mode = current_app.config["EMAIL_DELIVERY_MODE"].lower()
    sender = current_app.config["EMAIL_SENDER"]
    subject = "Your Trading Dashboard verification code"
    body = (
        "Your Trading Dashboard verification code is: "
        f"{code}\n\n"
        "You can open this email on your phone and enter the code on the signup page."
    )

    if mode == "console":
        current_app.logger.info("Verification email for %s: %s", recipient_email, body)
        return

    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient_email
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(
        current_app.config["SMTP_HOST"], current_app.config["SMTP_PORT"]
    ) as smtp:
        if current_app.config["SMTP_USE_TLS"]:
            smtp.starttls()
        username = current_app.config["SMTP_USERNAME"]
        password = current_app.config["SMTP_PASSWORD"]
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)
