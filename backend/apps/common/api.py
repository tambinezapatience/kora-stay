import logging

import redis
from django.db import DatabaseError, connection
from ninja import Router
from ninja.errors import HttpError
from pydantic import BaseModel

from config.settings.base import REDIS_HOST, REDIS_PASSWORD, REDIS_PORT

logger = logging.getLogger(__name__)
router = Router()


class HealthStatus(BaseModel):
    status: str


class ReadinessStatus(BaseModel):
    status: str
    database: str
    redis: str


@router.get("live", response=HealthStatus, auth=None)
def live(request):
    return {"status": "ok"}


@router.get("ready", response=ReadinessStatus, auth=None)
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError as exc:
        logger.error("Database readiness check failed", exc_info=exc)
        raise HttpError(503, "Service dependencies are unavailable") from exc

    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=True,
    )
    try:
        client.ping()
    except redis.RedisError as exc:
        logger.error("Redis readiness check failed", exc_info=exc)
        raise HttpError(503, "Service dependencies are unavailable") from exc
    finally:
        client.close()

    return {"status": "ok", "database": "ok", "redis": "ok"}
