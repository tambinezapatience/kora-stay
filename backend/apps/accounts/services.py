import hashlib

import redis
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.http import HttpRequest
from django.utils import timezone
from ninja.errors import HttpError

from apps.accounts.mfa import (
    encrypt_secret,
    generate_secret,
    provisioning_uri,
    verify_device_code,
)
from apps.accounts.models import MFADevice, User
from apps.audit.services import record_audit

LOGIN_ATTEMPT_LIMIT = 5
LOGIN_ATTEMPT_WINDOW_SECONDS = 300
MFA_ATTEMPT_LIMIT = 5
MFA_ATTEMPT_WINDOW_SECONDS = 300


def user_response(user: User) -> dict:
    try:
        device = user.mfa_device
    except MFADevice.DoesNotExist:
        device = None
    return {
        "id": user.pk,
        "email": user.email,
        "full_name": user.full_name,
        "is_staff": user.is_staff,
        "mfa_enabled": bool(device and device.is_enabled),
    }


def authenticated_user(request: HttpRequest) -> User:
    user = request.user
    if not user.is_authenticated:
        raise HttpError(401, "Authentication is required")
    try:
        device = user.mfa_device
    except MFADevice.DoesNotExist:
        device = None
    needs_mfa = (user.is_staff and settings.MFA_REQUIRED_FOR_STAFF) or bool(device and device.is_enabled)
    if needs_mfa and request.session.get("mfa_verified_user_id") != user.pk:
        raise HttpError(403, "MFA verification is required")
    return user


def _requires_mfa(user: User, device: MFADevice | None) -> bool:
    return bool(device and device.is_enabled) or (user.is_staff and settings.MFA_REQUIRED_FOR_STAFF)


def _mfa_attempt_key(user: User) -> str:
    return f"auth:mfa:user:{user.pk}"


def _check_mfa_attempt_limit(user: User) -> str:
    key = _mfa_attempt_key(user)
    try:
        if cache.get(key, 0) >= MFA_ATTEMPT_LIMIT:
            raise HttpError(429, "Too many invalid MFA codes; try again later")
    except redis.RedisError as exc:
        raise HttpError(503, "Authentication is temporarily unavailable") from exc
    return key


def _record_mfa_failure(key: str) -> None:
    try:
        if not cache.add(key, 1, MFA_ATTEMPT_WINDOW_SECONDS):
            cache.incr(key)
    except redis.RedisError as exc:
        raise HttpError(503, "Authentication is temporarily unavailable") from exc


def _clear_mfa_failures(key: str) -> None:
    try:
        cache.delete(key)
    except redis.RedisError as exc:
        raise HttpError(503, "Authentication is temporarily unavailable") from exc


def password_login(request: HttpRequest, email: str, password: str) -> dict:
    try:
        validate_email(email)
    except DjangoValidationError as exc:
        raise HttpError(401, "Invalid email or password") from exc

    normalized_email = email.strip().casefold()
    remote_addr = request.META.get("REMOTE_ADDR", "unknown")
    digest = hashlib.sha256(f"{remote_addr}:{normalized_email}".encode()).hexdigest()
    cache_key = f"auth:login:{digest}"
    try:
        attempts = cache.get(cache_key, 0)
    except redis.RedisError as exc:
        raise HttpError(503, "Authentication is temporarily unavailable") from exc
    if attempts >= LOGIN_ATTEMPT_LIMIT:
        raise HttpError(429, "Too many failed login attempts; try again later")

    user = authenticate(request, email=normalized_email, password=password)
    if user is None or not user.is_active:
        try:
            if not cache.add(cache_key, 1, LOGIN_ATTEMPT_WINDOW_SECONDS):
                cache.incr(cache_key)
        except redis.RedisError as exc:
            raise HttpError(503, "Authentication is temporarily unavailable") from exc
        record_audit(
            actor=None,
            hotel=None,
            action="login.failed",
            resource_type="authentication",
            result="failure",
        )
        raise HttpError(401, "Invalid email or password")
    record_audit(
        actor=user,
        hotel=None,
        action="login.success",
        resource_type="authentication",
        result="success",
    )
    try:
        _clear_mfa_failures(cache_key)
    except redis.RedisError as exc:
        raise HttpError(503, "Authentication is temporarily unavailable") from exc
    if request.user.is_authenticated:
        logout(request)

    device = MFADevice.objects.filter(user=user, is_enabled=True).first()
    if _requires_mfa(user, device):
        request.session.pop("mfa_verified_user_id", None)
        request.session["pending_mfa_user_id"] = user.pk
        request.session.set_expiry(300)
        setup_required = device is None
        return {
            "authenticated": False,
            "mfa_required": True,
            "mfa_setup_required": setup_required,
        }

    login(request, user)
    return {"authenticated": True, "user": user_response(user)}


def pending_mfa_user(request: HttpRequest) -> User:
    user_id = request.session.get("pending_mfa_user_id")
    if user_id is None:
        raise HttpError(401, "MFA authentication is required")
    try:
        return User.objects.get(pk=user_id, is_active=True)
    except User.DoesNotExist as exc:
        request.session.pop("pending_mfa_user_id", None)
        raise HttpError(401, "MFA authentication is required") from exc


def start_mfa_enrollment(user: User) -> str:
    existing = MFADevice.objects.filter(user=user, is_enabled=True).first()
    if existing is not None:
        raise HttpError(409, "An active MFA device already exists")
    secret = generate_secret()
    MFADevice.objects.update_or_create(
        user=user,
        defaults={
            "encrypted_secret": encrypt_secret(secret),
            "is_enabled": False,
            "last_verified_counter": -1,
            "confirmed_at": None,
        },
    )
    return provisioning_uri(secret, user.email)


def confirm_mfa_enrollment(request: HttpRequest, user: User, code: str) -> dict:
    cache_key = _check_mfa_attempt_limit(user)
    try:
        device = MFADevice.objects.get(user=user, is_enabled=False)
    except MFADevice.DoesNotExist as exc:
        raise HttpError(409, "No MFA enrollment is pending") from exc
    if not verify_device_code(device, code):
        _record_mfa_failure(cache_key)
        raise HttpError(400, "Invalid or already-used MFA code")
    _clear_mfa_failures(cache_key)
    device.is_enabled = True
    device.confirmed_at = timezone.now()
    device.save(update_fields=["is_enabled", "confirmed_at"])
    request.session.pop("pending_mfa_user_id", None)
    login(request, user)
    request.session["mfa_verified_user_id"] = user.pk
    return {"authenticated": True, "user": user_response(user)}


def verify_login_mfa(request: HttpRequest, code: str) -> dict:
    user = pending_mfa_user(request)
    cache_key = _check_mfa_attempt_limit(user)
    try:
        device = MFADevice.objects.get(user=user, is_enabled=True)
    except MFADevice.DoesNotExist as exc:
        raise HttpError(403, "MFA enrollment is required") from exc
    if not verify_device_code(device, code):
        _record_mfa_failure(cache_key)
        raise HttpError(401, "Invalid or already-used MFA code")
    cache.delete(cache_key)
    request.session.pop("pending_mfa_user_id", None)
    login(request, user)
    request.session["mfa_verified_user_id"] = user.pk
    return {"authenticated": True, "user": user_response(user)}
