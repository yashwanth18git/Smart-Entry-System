from database import get_db_connection

def verify_rfid(uid):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE rfid_uid = ?", (uid,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        # Return as a tuple to maintain compatibility with existing code
        # user[0] is id, user[1] is name, user[2] is dept, user[3] is role, user[4] is rfid, user[5] is face_blob
        return (
            user['id'],
            user['name'],
            user['department'],
            user['role'],
            user['rfid_uid'],
            user['face_blob']
        )
    return None
