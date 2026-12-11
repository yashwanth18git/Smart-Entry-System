import os
import numpy as np
import cv2
import time
try:
    import face_recognition
    HAS_FACE_REC = True
except ImportError:
    HAS_FACE_REC = False
    print("WARNING: face_recognition not installed. Face verification will be bypassed.")

from database import get_db_connection

def bytes_to_image(image_bytes):
    if not image_bytes: return None
    nparr = np.frombuffer(image_bytes, np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)

# Global cache for face encodings
# Format: {rfid_uid: {"name": name, "encoding": encoding}}
_encoding_cache = {}

def load_encodings():
    global _encoding_cache
    if not HAS_FACE_REC: 
        print("Face recognition not available, skipping cache load.")
        return
    
    start_time = time.time()
    print("Loading face encodings into cache...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name, rfid_uid, face_blob FROM users")
        users = cursor.fetchall()
        conn.close()

        print(f"Found {len(users)} users in database.")

        new_cache = {}
        for user in users:
            name = user["name"]
            rfid = user["rfid_uid"]
            face_blob = user["face_blob"]
            
            if not face_blob:
                print(f"  User {name}: No face blob found.")
                continue
                
            stored_img = bytes_to_image(face_blob)
            if stored_img is None:
                print(f"  User {name}: Could not decode face blob.")
                continue
                
            stored_rgb = cv2.cvtColor(stored_img, cv2.COLOR_BGR2RGB)
            stored_encodings = face_recognition.face_encodings(stored_rgb)
            
            if stored_encodings:
                new_cache[rfid] = {
                    "name": name,
                    "encoding": stored_encodings[0]
                }
                print(f"  User {name}: Encoding loaded successfully.")
            else:
                print(f"  User {name}: No face detected in stored image.")
        
        _encoding_cache = new_cache
        print(f"Loaded {len(_encoding_cache)} face encodings in {time.time()-start_time:.2f}s.")
    except Exception as e:
        print(f"Error loading encodings: {e}")

# Initial load
if HAS_FACE_REC:
    load_encodings()

def verify_face(stored_face_blob, captured_image_bytes):
    if not HAS_FACE_REC:
        return True # Simulation mode
        
    if not stored_face_blob or not captured_image_bytes:
        return False
        
    try:
        # Decode images from bytes
        captured_img = bytes_to_image(captured_image_bytes)
        
        if captured_img is None:
            print("Error: Could not decode captured image")
            return False
            
        # Get encodings for captured image
        captured_rgb = cv2.cvtColor(captured_img, cv2.COLOR_BGR2RGB)
        captured_encodings = face_recognition.face_encodings(captured_rgb)
        
        if not captured_encodings:
            print("No face detected in captured frame.")
            return False
            
        # Re-encode stored face (only one, so it's okay for verify_face)
        stored_img = bytes_to_image(stored_face_blob)
        if stored_img is None: return False
        stored_rgb = cv2.cvtColor(stored_img, cv2.COLOR_BGR2RGB)
        stored_encodings = face_recognition.face_encodings(stored_rgb)
        
        if not stored_encodings:
            print("No face detected in stored user image.")
            return False
            
        # Compare
        results = face_recognition.compare_faces([stored_encodings[0]], captured_encodings[0])
        return results[0]
        
    except Exception as e:
        print(f"Face verification error: {e}")
        return False

def identify_face(captured_image_bytes):
    if not HAS_FACE_REC:
        return "Simulated User", "00 00 00 00" # Simulation mode
        
    if not captured_image_bytes:
        return None, None
        
    try:
        captured_img = bytes_to_image(captured_image_bytes)
        if captured_img is None:
            return None, None
            
        captured_rgb = cv2.cvtColor(captured_img, cv2.COLOR_BGR2RGB)
        captured_encodings = face_recognition.face_encodings(captured_rgb)
        
        if not captured_encodings:
            print("DEBUG: No face detected in captured frame.")
            return None, None
            
        captured_encoding = captured_encodings[0]
        print(f"DEBUG: Face detected. Comparing against {len(_encoding_cache)} cached users...")
        
        # Use cache
        if not _encoding_cache:
            load_encodings()
            
        for rfid, data in _encoding_cache.items():
            results = face_recognition.compare_faces([data["encoding"]], captured_encoding)
            if results[0]:
                return data["name"], rfid
                    
        return None, None
    except Exception as e:
        print(f"Face identification error: {e}")
        return None, None
