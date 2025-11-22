import time
import bcrypt
import jwt
from functools import wraps
from django.conf import settings
from pymongo import MongoClient
from bson.objectid import ObjectId
from rest_framework.response import Response
from rest_framework import status

_client = None
_db = None

def get_db():
    global _client, _db
    if _client is None:
        _client = MongoClient(settings.MONGO_URI)
        _db = _client[settings.MONGO_DBNAME]
    return _db

# password utils
def hash_password(plain):
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def check_password(plain, hashed):
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False

# jwt utils
def create_token(email):
    payload = {
        "email": email,
        "exp": int(time.time()) + int(settings.JWT_EXP_SECONDS)
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
    # PyJWT >=2 returns string; ensure string
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token

def decode_token(token):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        return payload
    except Exception:
        return None

# decorator for view auth
def require_auth(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth.startswith("Bearer "):
            return Response({"error": "Authentication credentials were not provided"}, status=status.HTTP_401_UNAUTHORIZED)
        token = auth.split(" ", 1)[1].strip()
        payload = decode_token(token)
        if not payload or "email" not in payload:
            return Response({"error": "Invalid or expired token"}, status=status.HTTP_401_UNAUTHORIZED)
        # attach user email to request
        request.user_email = payload["email"]
        return view_func(request, *args, **kwargs)
    return wrapped

# ensure default admin
def ensure_default_admin():
    db = get_db()
    users = db.users
    admin = users.find_one({"email": "test@admin.com"})
    if not admin:
        hashed = hash_password("admin123")
        users.insert_one({"email": "test@admin.com", "password": hashed})
