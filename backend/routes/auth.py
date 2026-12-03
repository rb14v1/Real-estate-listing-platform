"""Authentication REST API routes for registration, login, and session lookup."""

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from database import get_users_collection
from models import AuthTokenResponse, UserLogin, UserPublic, UserRegister
from services.auth_service import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    get_current_user,
    register_user,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_endpoint(
    payload: UserRegister,
    users_collection: Collection = Depends(get_users_collection),
) -> AuthTokenResponse:
    """Register a new property owner or agent account."""
    try:
        return register_user(users_collection=users_collection, payload=payload)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/login", response_model=AuthTokenResponse)
def login_endpoint(
    payload: UserLogin,
    users_collection: Collection = Depends(get_users_collection),
) -> AuthTokenResponse:
    """Authenticate with email and password to receive a Bearer JWT."""
    try:
        return authenticate_user(users_collection=users_collection, payload=payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.get("/me", response_model=UserPublic)
def get_me_endpoint(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated user profile."""
    return current_user
