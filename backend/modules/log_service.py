from database import get_db_connection
from datetime import datetime

def save_log(name, rfid, status, person_count=1, captured_face_blob=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO entry_logs (name, rfid_uid, status, person_count, captured_face_blob, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, rfid, status, person_count, captured_face_blob, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    
    conn.commit()
    conn.close()
