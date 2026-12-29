import hmac
import time
from datetime import datetime, timezone

import pyotp
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import transaction

from apps.accounts.models import MFADevice


def _fernet() -> Fernet:
    return Fernet(settings.MFA_ENCRYPTION_KEY.encode())


def encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode()).decode()


def decrypt_secret(device: MFADevice) -> str:
    try:
        return _fernet().decrypt(device.encrypted_secret.encode()).decode()
    except (InvalidToken, UnicodeDecodeError) as exc:
        raise ValueError("Stored MFA secret could not be decrypted") from exc


def generate_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="Kora Stay")


def matching_counter(secret: str, code: str, now: float | None = None) -> int | None:
    if len(code) != 6 or not code.isdigit():
        return None
    totp = pyotp.TOTP(secret)
    current_counter = int((time.time() if now is None else now) // totp.interval)
    for counter in range(current_counter - 1, current_counter + 2):
        moment = datetime.fromtimestamp(counter * totp.interval, tz=timezone.utc)
        if hmac.compare_digest(totp.at(moment), code):
            return counter
    return None


def verify_device_code(device: MFADevice, code: str, now: float | None = None) -> bool:
    with transaction.atomic():
        locked_device = MFADevice.objects.select_for_update().get(pk=device.pk)
        counter = matching_counter(decrypt_secret(locked_device), code, now)
        if counter is None or counter <= locked_device.last_verified_counter:
            return False
        locked_device.last_verified_counter = counter
        locked_device.save(update_fields=["last_verified_counter"])
        device.last_verified_counter = counter
        return True
