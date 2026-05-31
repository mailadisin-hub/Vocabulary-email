import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from flask import render_template

GMAIL_USER = os.environ.get('GMAIL_USER', '')
GMAIL_APP_PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')
FROM_NAME = os.environ.get('FROM_NAME', '11+ Vocab Weekly')
APP_URL = os.environ.get('APP_URL', 'http://localhost:5000')


def _send(to_email, subject, html_body):
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        print(f"[EMAIL] Gmail not configured — would send to {to_email}: {subject}")
        return True

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = f"{FROM_NAME} <{GMAIL_USER}>"
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_USER, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] {to_email}: {e}")
        return False


def send_weekly_email(subscriber, words, pack_number):
    unsubscribe_url = f"{APP_URL}/unsubscribe/{subscriber.unsubscribe_token}"
    html_body = render_template(
        'email/weekly_vocab.html',
        words=words,
        pack_number=pack_number,
        subscriber_name=subscriber.name or 'there',
        unsubscribe_url=unsubscribe_url,
    )
    subject = f"Week {pack_number}: Your 11+ Vocabulary Words 📚"
    return _send(subscriber.email, subject, html_body)


def send_test_email(to_email, words, pack_number=1):
    unsubscribe_url = f"{APP_URL}/unsubscribe/test-token"
    html_body = render_template(
        'email/weekly_vocab.html',
        words=words,
        pack_number=pack_number,
        subscriber_name='Test User',
        unsubscribe_url=unsubscribe_url,
    )
    subject = f"[TEST] Week {pack_number}: Your 11+ Vocabulary Words 📚"
    return _send(to_email, subject, html_body)
