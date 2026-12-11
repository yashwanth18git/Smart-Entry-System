from pydantic import BaseModel

class RFIDRequest(BaseModel):
    uid:str

class UserModel(BaseModel):
    name: str
    department: str
    role: str
    rfid_uid: str
    face_path: str

class LoginRequest(BaseModel):
    username: str
    password: str
