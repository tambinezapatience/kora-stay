import time
from datetime import datetime, timezone
from unittest.mock import patch

import pyotp
import pytest
from django.test import Client
from django.test import RequestFactory
from django.utils.crypto import get_random_string
from ninja.errors import HttpError

from apps.accounts.mfa import decrypt_secret, encrypt_secret, generate_secret, matching_counter
from apps.accounts.models import MFADevice, User
from apps.accounts.services import authenticated_user, verify_login_mfa

@pytest.fixture(autouse=True)
def no_tenant_db_context(monkeypatch):
    monkeypatch.setattr(
        "apps.access_control.middleware.clear_tenant_context",
        lambda: None,
    )
    monkeypatch.setattr(
        "apps.accounts.services.record_audit",
        lambda **kwargs: None,
    )


def test_user_password_uses_argon2id():
    user = User(email="owner@example.test", full_name="Owner")
    user.set_password("Correct-Long-Passphrase-981")

    assert user.password.startswith("argon2$argon2id$")
    assert user.check_password("Correct-Long-Passphrase-981")
    assert not user.check_password("incorrect")


def test_mfa_secret_is_encrypted_and_decryptable():
    secret = generate_secret()
    device = MFADevice(encrypted_secret=encrypt_secret(secret))

    assert secret not in device.encrypted_secret
    assert decrypt_secret(device) == secret


def test_totp_matching_rejects_malformed_and_accepts_valid_code():
    secret = generate_secret()
    now = time.time()
    code = pyotp.TOTP(secret).at(datetime.fromtimestamp(now, tz=timezone.utc))

    assert matching_counter(secret, code, now) is not None
    assert matching_counter(secret, "not-a-code", now) is None
    assert matching_counter(secret, get_random_string(6, allowed_chars="abcdef"), now) is None


def test_login_requires_csrf_token():
    client = Client(enforce_csrf_checks=True)
    csrf_response = client.get("/api/auth/csrf")

    assert csrf_response.status_code == 200
    token = csrf_response.json()["csrf_token"]
    email = f"csrf-{get_random_string(10).lower()}@example.test"
    with patch("apps.accounts.services.authenticate", return_value=None):
        missing_token = client.post(
            "/api/auth/login",
            data={"email": email, "password": "Correct-Long-Passphrase-981"},
            content_type="application/json",
        )
        response = client.post(
            "/api/auth/login",
            data={"email": email, "password": "Correct-Long-Passphrase-981"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

    assert missing_token.status_code == 403
    assert response.status_code == 401


def test_invalid_login_does_not_authenticate():
    email = f"invalid-{get_random_string(10).lower()}@example.test"
    with patch("apps.accounts.services.authenticate", return_value=None):
        response = Client().post(
            "/api/auth/login",
            data={"email": email, "password": "Correct-Long-Passphrase-981"},
            content_type="application/json",
        )

    assert response.status_code == 401


def test_login_rate_limit_rejects_before_password_authentication():
    with (
        patch("apps.accounts.services.cache.get", return_value=5),
        patch("apps.accounts.services.authenticate") as authenticate,
    ):
        response = Client().post(
            "/api/auth/login",
            data={
                "email": f"limited-{get_random_string(10).lower()}@example.test",
                "password": "Correct-Long-Passphrase-981",
            },
            content_type="application/json",
        )

    assert response.status_code == 429
    authenticate.assert_not_called()


def test_staff_session_requires_verified_mfa():
    request = RequestFactory().get("/api/auth/me")
    request.user = User(pk=17, email="staff@example.test", full_name="Staff", is_staff=True)
    request.user._state.fields_cache["mfa_device"] = None
    request.session = {}

    with pytest.raises(HttpError) as error:
        authenticated_user(request)

    assert error.value.status_code == 403
    request.session["mfa_verified_user_id"] = request.user.pk
    assert authenticated_user(request) is request.user


def test_mfa_attempt_limit_blocks_before_device_verification():
    request = RequestFactory().post("/api/auth/mfa/verify")
    request.session = {"pending_mfa_user_id": 23}
    user = User(pk=23, email="staff@example.test", full_name="Staff", is_staff=True)

    with (
        patch("apps.accounts.services.pending_mfa_user", return_value=user),
        patch("apps.accounts.services.cache.get", return_value=5),
        pytest.raises(HttpError) as error,
    ):
        verify_login_mfa(request, "000000")

    assert error.value.status_code == 429
