import cv2
from config import CAMERA_INDEX
import os
import numpy as np

# Flag to skip camera if it's causing issues (Set to False for production)
SKIP_CAMERA = False 

_cap = None

def get_camera():
    global _cap
    if _cap is None:
        # Use DirectShow backend for faster startup on Windows
        _cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not _cap.isOpened():
            _cap = None
            return None
    return _cap

def capture_image():
    if SKIP_CAMERA:
        # Return a dummy black image for simulation
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        _, buffer = cv2.imencode(".jpg", img)
        return buffer.tobytes()

    # Open camera, capture one frame, and release immediately
    # This allows the dashboard to use the camera for registration
    cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"ERROR: Could not open camera {CAMERA_INDEX}")
        return None
        
    # Read a few frames to let the auto-exposure settle
    for _ in range(5):
        cap.read()
        
    ret, frame = cap.read()
    cap.release() # Release immediately
    
    if ret:
        # Save a debug image for troubleshooting
        cv2.imwrite("evidence/images/debug_capture.jpg", frame)
        _, buffer = cv2.imencode(".jpg", frame)
        return buffer.tobytes()
        
    return None

def release_camera():
    global _cap
    if _cap is not None:
        _cap.release()
        _cap = None
