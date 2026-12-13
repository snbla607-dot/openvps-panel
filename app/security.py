import os, secrets, hashlib
from passlib.context import CryptContext
from fastapi import Request, HTTPException

pwd = CryptContext(schemes=["argon2"], deprecated="auto")
def hash_password(value): return pwd.hash(value)
def verify_password(value, hashed): return pwd.verify(value, hashed)
def token_hash(value): return hashlib.sha256(value.encode()).hexdigest()
def new_token(): return secrets.token_urlsafe(48)

def current_user(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(401, "Login required")
    return user

def admin_user(request: Request):
    user = current_user(request)
    if user.get("role") != "admin":
        raise HTTPException(403, "Admin access required")
    return user
