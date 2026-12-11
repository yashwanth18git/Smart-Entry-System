from fastapi import APIRouter
from database import get_db_connection
from models import UserModel

import base64
import os
import cv2
import numpy as np
try:
    import face_recognition
    HAS_FACE_REC = True
except ImportError:
    HAS_FACE_REC = False

router = APIRouter()

@router.post("/users")
def add_user(user:UserModel):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check if face_path contains base64 data (it's actually the image data now)
        face_blob = None
        if user.face_path.startswith("data:image"):
            # Extract base64 part
            header, encoded = user.face_path.split(",", 1)
            face_blob = base64.b64decode(encoded)
        else:
            # Fallback if it's just a path for some reason (though we want to avoid this)
            if os.path.exists(user.face_path):
                with open(user.face_path, "rb") as f:
                    face_blob = f.read()

        if face_blob and HAS_FACE_REC:
            nparr = np.frombuffer(face_blob, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is not None:
                rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                encodings = face_recognition.face_encodings(rgb_img)
                if not encodings:
                    return {"status": "error", "message": "No face detected in the provided image. Please try again."}
            else:
                return {"status": "error", "message": "Could not decode image data."}

        cursor.execute('''
            INSERT INTO users (name, department, role, rfid_uid, face_blob)
            VALUES (?, ?, ?, ?, ?)
        ''', (user.name, user.department, user.role, user.rfid_uid, face_blob))
        conn.commit()
        
        # Refresh cache
        from modules.face_verify import load_encodings
        load_encodings()
    except Exception as e:
        print(f"Error adding user: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()

    return {
        "status":"success"
    }

@router.get("/users")
def get_users():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Exclude face_blob from the list to avoid JSON serialization issues and large payloads
    cursor.execute("SELECT id, name, department, role, rfid_uid FROM users")
    users = cursor.fetchall()
    conn.close()
    
    # Check cache to see who has valid face encodings
    from modules.face_verify import _encoding_cache
    
    user_list = []
    for u in users:
        user_dict = dict(u)
        user_dict["has_face"] = user_dict["rfid_uid"] in _encoding_cache
        user_list.append(user_dict)
    
    return user_list

@router.delete("/users/{user_id}")
def delete_user(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        
        # Refresh cache
        from modules.face_verify import load_encodings
        load_encodings()
        
        return {"status": "success"}
    except Exception as e:
        print(f"Error deleting user: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()
