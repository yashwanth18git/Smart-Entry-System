from fastapi import APIRouter
import state
from modules.rfid_verify import verify_rfid
from modules.camera_service import capture_image
from modules.face_verify import verify_face, identify_face
from modules.person_counter import count_persons
from modules.log_service import save_log
from modules.alert_service import send_security_alert
import time

router = APIRouter()

@router.get("/verify/{uid}")
def verify(uid:str):
    start_time = time.time()
    try:
        # If UID is "face", we try to identify by face only
        if uid.lower() == "face":
            t1 = time.time()
            image_bytes = capture_image()
            t2 = time.time()
            name, rfid = identify_face(image_bytes)
            t3 = time.time()
            
            print(f"DEBUG: Capture={t2-t1:.2f}s, Identify={t3-t2:.2f}s, Total={t3-start_time:.2f}s")

            if name is None:
                save_log("Unknown", "FACE", "DENIED", 0, captured_face_blob=image_bytes)
                return {"status": "DENY", "reason": "Face Not Recognized"}
            
            count = count_persons(image_bytes)
            t4 = time.time()
            print(f"DEBUG: YOLO={t4-t3:.2f}s")
            
            save_log(name, rfid, "ALLOWED", count, captured_face_blob=image_bytes)
            return {
                "status": "ALLOW",
                "name": name,
                "count": count
            }

        # Original RFID flow
        user = verify_rfid(uid)

        if user is None:
            image_bytes = capture_image() # Capture even for unknown RFID
            state.LATEST_UNKNOWN_UID = uid
            save_log(
                "Unknown",
                uid,
                "DENIED",
                captured_face_blob=image_bytes
            )
            send_security_alert("Unknown", uid, "Unknown RFID Tag")

            return {
                "status":"DENY",
                "reason":"RFID Not Found"
            }

        # RFID Matched
        image_bytes = capture_image()
        
        # Check face - MUST match for access
        face_ok = verify_face(
            user[5], 
            image_bytes
        )

        if not face_ok:
            print(f"DEBUG: Face mismatch for user {user[1]}. Access Denied.")
            save_log(
                user[1],
                uid,
                "FACE_MISMATCH",
                captured_face_blob=image_bytes
            )
            send_security_alert(user[1], uid, "Face Mismatch - Access Denied")
            return {
                "status":"DENY",
                "reason":"Face Mismatch"
            }

        # Face and RFID both matched
        count = count_persons(image_bytes)

        if count > 1:
            send_security_alert(user[1], uid, f"Tailgating Detected: {count} persons")
            save_log(
                user[1],
                uid,
                "DENIED", # Changed from ALLOWED
                person_count=count,
                captured_face_blob=image_bytes
            )
            return {
                "status":"DENY", # Changed from ALLOWED
                "reason": "Tailgating Detected"
            }

        save_log(
            user[1],
            uid,
            "ALLOWED",
            person_count=count,
            captured_face_blob=image_bytes
        )

        return {
            "status":"ALLOW",
            "name":user[1],
            "count": count
        }
    except Exception as e:
        print(f"CRITICAL ERROR in verify: {e}")
        return {
            "status": "DENY",
            "reason": "System Error"
        }

@router.get("/verify_face")
def verify_face_only():
    return verify("face")