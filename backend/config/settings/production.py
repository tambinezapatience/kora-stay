import os

from .base import *  # noqa: F403

DEBUG = False
if SECRET_KEY.startswith("change-me") or len(SECRET_KEY) < 50:  # noqa: F405
    raise RuntimeError("Production DJANGO_SECRET_KEY must be a strong, non-placeholder value")

if not ALLOWED_HOSTS:  # noqa: F405
    raise RuntimeError("Production DJANGO_ALLOWED_HOSTS must not be empty")

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
