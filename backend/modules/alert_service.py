try:
    import yagmail
    HAS_YAGMAIL = True
except ImportError:
    HAS_YAGMAIL = False
    print("WARNING: yagmail not installed. Email alerts will be disabled.")
    
from config import ENABLE_EMAIL_ALERTS, ADMIN_EMAIL, EMAIL_USER, EMAIL_PASS

def send_security_alert(user_name, rfid, reason):
    if not ENABLE_EMAIL_ALERTS or not HAS_YAGMAIL:
        print(f"SECURITY ALERT: {reason} for {user_name} (RFID: {rfid})")
        return
        
    try:
        yag = yagmail.SMTP(EMAIL_USER, EMAIL_PASS)
        subject = f"SECURITY ALERT: {reason}"
        contents = [
            f"An unauthorized entry attempt was detected.",
            f"User: {user_name}",
            f"RFID UID: {rfid}",
            f"Reason: {reason}"
        ]
        yag.send(ADMIN_EMAIL, subject, contents)
        print("Alert email sent successfully.")
    except Exception as e:
        print(f"Failed to send email alert: {e}")
