"""Authentication, password hashing, and JWT verification services."""

import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from config import get_settings
from database import get_users_collection
from models import (
    AuthTokenResponse,
    UserLogin,
    UserPublic,
    UserRegister,
    UserRole,
)

_bearer_scheme = HTTPBearer(auto_error=False)

_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_KEY_LEN = 32


class EmailAlreadyRegisteredError(ValueError):
    """Raised when attempting to register with an email already in use."""


class InvalidCredentialsError(ValueError):
    """Raised when login email or password does not match."""


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random 16-byte salt."""
    salt = os.urandom(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_KEY_LEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time."""
    try:
        scheme, n_str, r_str, p_str, salt_hex, expected_hex = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_str),
            r=int(r_str),
            p=int(p_str),
            dklen=len(bytes.fromhex(expected_hex)),
        )
        return hmac.compare_digest(derived.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


def serialize_user(document: Dict[str, Any]) -> UserPublic:
    """Convert a MongoDB user document into a safe public user model."""
    return UserPublic(
        id=str(document["_id"]),
        name=document["name"],
        email=document["email"],
        role=UserRole(document.get("role", UserRole.OWNER.value)),
        created_at=document["created_at"],
    )


def create_access_token(user: UserPublic) -> str:
    """Create a signed HS256 JWT for an authenticated user."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def register_user(users_collection: Collection, payload: UserRegister) -> AuthTokenResponse:
    """Create a new owner or agent account and issue a JWT access token."""
    existing = users_collection.find_one({"email": payload.email})
    if existing is not None:
        raise EmailAlreadyRegisteredError("An account with this email already exists.")

    now = datetime.now(timezone.utc)
    document = {
        "name": payload.name,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": payload.role.value,
        "created_at": now,
    }

    try:
        result = users_collection.insert_one(document)
    except DuplicateKeyError as exc:
        raise EmailAlreadyRegisteredError("An account with this email already exists.") from exc

    document["_id"] = result.inserted_id
    user = serialize_user(document)
    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=user)


def authenticate_user(users_collection: Collection, payload: UserLogin) -> AuthTokenResponse:
    """Verify email/password credentials and return a JWT access token."""
    document = users_collection.find_one({"email": payload.email})
    if document is None or not verify_password(payload.password, document.get("password_hash", "")):
        raise InvalidCredentialsError("Invalid email or password.")

    user = serialize_user(document)
    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=user)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    users_collection: Collection = Depends(get_users_collection),
) -> UserPublic:
    """Validate the Bearer JWT and return the authenticated user or raise 401."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_settings()
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = payload.get("sub")
        if not user_id or not ObjectId.is_valid(user_id):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user_doc = users_collection.find_one({"_id": ObjectId(user_id)})
    if user_doc is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user account was not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return serialize_user(user_doc)


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    users_collection: Collection = Depends(get_users_collection),
) -> Optional[UserPublic]:
    """Return the authenticated user if a valid Bearer JWT is supplied, otherwise None."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials=credentials, users_collection=users_collection)
    except HTTPException:
        return None


def require_admin(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """Ensure the authenticated user holds administrator privileges."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges are required for this action.",
        )
    return current_user
