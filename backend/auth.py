"""JWT authentication and Role-Based Access Control (ADMIN, LIBRARIAN, STUDENT)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Callable, Optional, Set

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import User, get_db, verify_password

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)
REVOKED_TOKENS: Set[str] = set()


def create_access_token(user: User) -> str:
    """Issue an HS256 JWT containing user identity and role claims."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "uid": user.id,
        "role": user.role,
        "student_id": user.student_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate an HS256 JWT."""
    if token in REVOKED_TOKENS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out")
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token") from exc


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate by case-insensitive username or email against bcrypt hash."""
    clean = username.strip()
    user = db.query(User).filter(User.username.ilike(clean)).first()
    if not user:
        user = db.query(User).filter(User.email.ilike(clean)).first()
    if not user or not user.is_active:
        return None
    if not verify_password(password.strip(), user.hashed_password):
        return None
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve authenticated User from Authorization: Bearer <jwt>."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    user = db.query(User).filter(User.username == username).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Resolve User if Bearer token is provided; return None otherwise."""
    if credentials is None or not credentials.credentials:
        return None
    return get_current_user(credentials, db)


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """FastAPI dependency enforcing RBAC role membership."""
    allowed = {r.upper() for r in allowed_roles}

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.upper() not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks permission. Required: {', '.join(sorted(allowed))}",
            )
        return current_user

    return _checker


def serialize_user(user: User) -> dict:
    """Serialize safe public user fields (excluding hashed_password)."""
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "student_id": user.student_id,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
