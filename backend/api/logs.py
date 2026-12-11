from fastapi import APIRouter
from database import get_db_connection

import base64

router = APIRouter()

@router.get("/logs")
def get_logs():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Join with users table to get the original face_blob (stored photo)
        cursor.execute('''
            SELECT 
                l.*, 
                u.face_blob as stored_face_blob 
            FROM entry_logs l
            LEFT JOIN users u ON l.rfid_uid = u.rfid_uid
            ORDER BY l.timestamp DESC
        ''')
        logs = cursor.fetchall()
        conn.close()
        
        results = []
        for log in logs:
            log_dict = dict(log)
            # Convert blobs to base64
            if log_dict['captured_face_blob']:
                log_dict['captured_image_base64'] = base64.b64encode(log_dict['captured_face_blob']).decode('utf-8')
            else:
                log_dict['captured_image_base64'] = None
                
            if log_dict['stored_face_blob']:
                log_dict['stored_image_base64'] = base64.b64encode(log_dict['stored_face_blob']).decode('utf-8')
            else:
                log_dict['stored_image_base64'] = None
            
            # Remove binary data from response
            del log_dict['captured_face_blob']
            del log_dict['stored_face_blob']
            results.append(log_dict)
            
        return results
    except Exception as e:
        print(f"Error fetching logs: {e}")
        return []
