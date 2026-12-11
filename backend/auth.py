"""JWT authentication (Access + Refresh tokens), revocation, RBAC & SlowAPI rate limiting."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional, Set

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import RevokedToken, User, get_db, verify_password

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)
REVOKED_TOKENS: Set[str] = set()
limiter = Limiter(key_func=get_remote_address, enabled=settings.rate_limit_enabled)


def create_access_token(user: User) -> str:
    """Issue a short-lived HS256 JWT access token with unique jti."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "uid": user.id,
        "role": user.role,
        "student_id": user.student_id,
        "type": "access",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user: User) -> str:
    """Issue a longer-lived HS256 refresh token stored in an HTTP-only cookie."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "uid": user.id,
        "type": "refresh",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.refresh_token_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def revoke_token_entry(db: Session, raw_token: str, token_type: str = "ACCESS") -> None:
    """Revoke raw JWT + jti in both memory cache and persistent revoked_tokens table."""
    REVOKED_TOKENS.add(raw_token)
    try:
        payload = jwt.decode(raw_token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm], options={"verify_exp": False})
        jti = payload.get("jti")
        if jti:
            REVOKED_TOKENS.add(jti)
            if not db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first():
                db.add(RevokedToken(token_jti=jti, token_type=token_type.upper()))
                db.commit()
    except Exception:
        pass


def decode_access_token(token: str, expected_type: str = "access", db: Optional[Session] = None) -> dict:
    """Decode and validate an HS256 JWT (access or refresh) enforcing revocation."""
    if token in REVOKED_TOKENS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out")
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token") from exc

    tok_type = payload.get("type", "access")
    if tok_type != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Expected {expected_type} token")

    jti = payload.get("jti")
    if jti:
        if jti in REVOKED_TOKENS:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out")
        if db is not None and db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first():
            REVOKED_TOKENS.add(jti)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out")
    return payload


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
    payload = decode_access_token(credentials.credentials, expected_type="access", db=db)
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
