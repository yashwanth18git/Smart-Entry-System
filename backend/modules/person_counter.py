import cv2
import numpy as np
try:
    from ultralytics import YOLO
    HAS_YOLO = True
    # Load a small, fast model
    model = YOLO("yolov8n.pt")
except ImportError:
    HAS_YOLO = False
    print("WARNING: ultralytics (YOLO) not installed. Tailgating detection will be bypassed.")

def count_persons(image_bytes):
    if not HAS_YOLO:
        return 1 # Simulation mode (always 1 person)
        
    if not image_bytes:
        return 0
        
    # Decode bytes to OpenCV image
    nparr = np.frombuffer(image_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    results = model(frame, verbose=False)
    count = 0
    
    for result in results:
        for box in result.boxes:
            # Class 0 is 'person' in COCO dataset
            if int(box.cls[0]) == 0:
                count += 1
                
    return count
