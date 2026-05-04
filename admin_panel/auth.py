import os
import secrets
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv

load_dotenv()
ADMIN_PANEL_TOKEN = os.getenv("ADMIN_PANEL_TOKEN", "your_very_secret_admin_token_here")
security = HTTPBearer()

import hmac
import hashlib
import time

def verify_token(request: Request):
    # 1. Check Cookie (for browser access)
    token = request.cookies.get("session_token")
    if token == ADMIN_PANEL_TOKEN:
        return token
        
    # 2. Check Authorization Header (for API/Stream)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        if token == ADMIN_PANEL_TOKEN:
            return token
            
    # If both fail, redirect to login or raise 401
    raise HTTPException(status_code=401, detail="Unauthorized")

def generate_login_code():
    timestamp = str(int(time.time()))
    signature = hmac.new(ADMIN_PANEL_TOKEN.encode(), timestamp.encode(), hashlib.sha256).hexdigest()
    return f"{timestamp}.{signature}"

def verify_login_code(code: str) -> bool:
    try:
        timestamp, signature = code.split('.')
        if int(time.time()) - int(timestamp) > 300: # 5 minutes expiry
            return False
        expected_signature = hmac.new(ADMIN_PANEL_TOKEN.encode(), timestamp.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected_signature, signature)
    except Exception:
        return False
