from unittest.mock import patch

from django.test import Client


def test_liveness_endpoint_is_available():
    response = Client().get("/api/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_endpoint_checks_database_and_redis():
    with (
        patch("apps.common.api.connection.cursor") as db_cursor,
        patch("apps.common.api.redis.Redis") as redis_client,
    ):
        response = Client().get("/api/health/ready")

    db_cursor.assert_called_once_with()
    redis_client.return_value.ping.assert_called_once_with()
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
        "redis": "ok",
    }
