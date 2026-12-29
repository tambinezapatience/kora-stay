import os

os.environ.setdefault("FASTAPI_INTERNAL_SERVICE_TOKEN", "test-service-token-0123456789abcdef")
os.environ.setdefault("REDIS_PASSWORD", "test-redis-password")

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_liveness_endpoint():
    with TestClient(app) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_internal_endpoint_requires_service_authentication():
    with TestClient(app) as client:
        unauthorized = client.get("/internal/health")
        authorized = client.get(
            "/internal/health",
            headers={
                "X-Service-Token": settings.fastapi_internal_service_token.get_secret_value()
            },
        )

    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
