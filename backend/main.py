from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from api import users, verify, logs, auth
import state

app = FastAPI()

app.include_router(users.router, prefix="/api")
app.include_router(verify.router, prefix="/api")
app.include_router(logs.router, prefix="/api")
app.include_router(auth.router, prefix="/api")

# Global state for manual override
MANUAL_OPEN_REQUEST = False

@app.get("/api/gate/status")
def get_gate_status():
    global MANUAL_OPEN_REQUEST
    status = MANUAL_OPEN_REQUEST
    MANUAL_OPEN_REQUEST = False # Reset after being read by ESP32
    return {"open": status}

@app.post("/api/gate/open")
def open_gate_manually():
    global MANUAL_OPEN_REQUEST
    MANUAL_OPEN_REQUEST = True
    return {"status": "success"}

@app.get("/api/latest_uid")
def get_latest_uid():
    return {"uid": state.LATEST_UNKNOWN_UID}

@app.get("/")
def home():
    return {"status":"running"}

app.mount("/dashboard", StaticFiles(directory="../dashboard", html=True), name="dashboard")
app.mount("/evidence", StaticFiles(directory="evidence"), name="evidence")
app.mount("/faces", StaticFiles(directory="faces"), name="faces")
