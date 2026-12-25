import hmac
import os
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.main import AdminLogin, Login, Signup, User, current_user, db_session, enforce_rate_limit, hash_password, token_for, verify_password

router = APIRouter()

@router.post("/api/auth/signup", status_code=status.HTTP_201_CREATED)
def signup(data: Signup, request: Request, db: Session = Depends(db_session)):
    enforce_rate_limit(f"signup:{request.client.host if request.client else 'unknown'}", 5, 900)
    email = data.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists.")
    user = User(first_name=data.first_name.strip(), last_name=data.last_name.strip(), email=email, password_hash=hash_password(data.password), role=data.role)
    db.add(user); db.commit(); db.refresh(user)
    return {"message": "Account created. Welcome to Aushadi Veda.", "access_token": token_for(user), "token_type": "bearer", "user": {"first_name": user.first_name, "email": user.email, "role": user.role}}

@router.post("/api/auth/login")
def login(data: Login, request: Request, db: Session = Depends(db_session)):
    enforce_rate_limit(f"login:{request.client.host if request.client else 'unknown'}", 10, 900)
    user = db.scalar(select(User).where(User.email == data.email.lower().strip()))
    if not user or user.role != data.role or not verify_password(data.password, user.password_hash): raise HTTPException(401, "Email, password or account type is incorrect.")
    return {"message": "Signed in successfully.", "access_token": token_for(user), "token_type": "bearer", "user": {"first_name": user.first_name, "email": user.email, "role": user.role}}

@router.post("/api/admin/login")
def admin_login(data: AdminLogin, request: Request, db: Session = Depends(db_session)):
    enforce_rate_limit(f"admin-login:{request.client.host if request.client else 'unknown'}", 6, 900)
    username = os.getenv("ADMIN_USERNAME", "")
    configured_password = os.getenv("ADMIN_PASSWORD", "")
    if not username or not configured_password:
        raise HTTPException(503, "Admin login is not configured on the server.")
    valid = hmac.compare_digest(data.username, username) and hmac.compare_digest(data.password, configured_password)
    admin = db.scalar(select(User).where(User.role == "admin", User.email == f"{username.lower()}@admin.aushadiveda.local"))
    if not valid or not admin:
        raise HTTPException(401, "Admin username or password is incorrect.")
    return {"message": "Admin signed in.", "access_token": token_for(admin), "token_type": "bearer", "user": {"first_name": admin.first_name, "email": admin.email, "role": admin.role}}

@router.get("/api/me")
def me(user: User = Depends(current_user)):
    return {"first_name": user.first_name, "last_name": user.last_name, "email": user.email, "role": user.role}

@router.post("/api/seller/activate")
def activate_seller(user: User = Depends(current_user), db: Session = Depends(db_session)):
    raise HTTPException(409, "Seller accounts have their own login. Sign out and register a separate seller account.")
