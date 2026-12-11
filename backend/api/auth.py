from fastapi import APIRouter, HTTPException
from database import get_db_connection
from models import LoginRequest

router = APIRouter()

@router.post("/login")
def login(req: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM admins WHERE username = ? AND password = ?", (req.username, req.password))
    admin = cursor.fetchone()
    conn.close()
    
    if admin:
        return {"status": "success", "username": admin["username"]}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")
