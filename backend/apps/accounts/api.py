from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.middleware.csrf import get_token
from ninja import Router
from ninja.errors import HttpError

from apps.accounts.schemas import (
    LoginIn,
    LoginOut,
    MFASetupOut,
    MFACodeIn,
    PasswordChangeIn,
    UserOut,
)
from apps.accounts.services import (
    authenticated_user,
    confirm_mfa_enrollment,
    password_login,
    pending_mfa_user,
    start_mfa_enrollment,
    user_response,
    verify_login_mfa,
)

router = Router()


@router.get("csrf", auth=None)
def csrf_token(request):
    return {"csrf_token": get_token(request)}


@router.post("login", response=LoginOut, auth=None)
def login_view(request, payload: LoginIn):
    return password_login(request, payload.email, payload.password)


@router.post("logout", auth=None)
def logout_view(request):
    if not request.user.is_authenticated:
        raise HttpError(401, "Authentication is required")
    logout(request)
    return {"authenticated": False}


@router.get("me", response=UserOut, auth=None)
def me(request):
    return user_response(authenticated_user(request))


@router.post("password/change", auth=None)
def change_password(request, payload: PasswordChangeIn):
    user = authenticated_user(request)
    if not user.check_password(payload.current_password):
        raise HttpError(400, "Current password is incorrect")
    try:
        validate_password(payload.new_password, user)
    except DjangoValidationError as exc:
        raise HttpError(400, "; ".join(exc.messages)) from exc
    user.set_password(payload.new_password)
    user.save(update_fields=["password", "updated_at"])
    update_session_auth_hash(request, user)
    return {"changed": True}


@router.post("mfa/enroll", response=MFASetupOut, auth=None)
def enroll_mfa(request):
    if request.user.is_authenticated:
        user = request.user
    else:
        user = pending_mfa_user(request)
    uri = start_mfa_enrollment(user)
    return {"provisioning_uri": uri}


@router.post("mfa/confirm", response=LoginOut, auth=None)
def confirm_mfa(request, payload: MFACodeIn):
    user = request.user if request.user.is_authenticated else pending_mfa_user(request)
    return confirm_mfa_enrollment(request, user, payload.code)


@router.post("mfa/verify", response=LoginOut, auth=None)
def verify_mfa(request, payload: MFACodeIn):
    if request.user.is_authenticated:
        raise HttpError(409, "The session is already authenticated")
    return verify_login_mfa(request, payload.code)
