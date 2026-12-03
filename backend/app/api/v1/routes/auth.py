"""Public registration/login and authenticated identity endpoints."""

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, DBSession, SettingsDep
from app.core.security import create_access_token
from app.schemas.auth import AccessTokenResponse, LoginRequest, RegistrationRequest, UserResponse
from app.schemas.common import ERROR_RESPONSES
from app.services.auth import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="Register customer account", responses=ERROR_RESPONSES)
def register(payload: RegistrationRequest, db: DBSession) -> UserResponse:
    """Create a customer account; administrator roles cannot be self-assigned."""
    return UserResponse.model_validate(register_user(db, payload))


@router.post("/login", response_model=AccessTokenResponse, summary="Log in and issue bearer token", responses=ERROR_RESPONSES)
def login(
    payload: LoginRequest,
    response: Response,
    db: DBSession,
    settings: SettingsDep,
) -> AccessTokenResponse:
    """Verify credentials and issue a short-lived signed bearer access token."""
    user = authenticate_user(db, payload)
    response.headers["Cache-Control"] = "no-store"
    return AccessTokenResponse(
        access_token=create_access_token(user_id=user.id, settings=settings),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserResponse, summary="Get current authenticated user", responses=ERROR_RESPONSES)
def current_user(current_user: CurrentUser) -> UserResponse:
    """Return the user resolved from the signed bearer token, never a client ID."""
    return UserResponse.model_validate(current_user)
