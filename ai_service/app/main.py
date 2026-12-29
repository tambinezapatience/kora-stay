import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

import redis.asyncio as redis
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pythonjsonlogger.json import JsonFormatter

from app.core.auth import require_internal_service_token
from app.core.config import settings

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
logger = logging.getLogger("kora.ai_service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password.get_secret_value(),
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=True,
    )
    app.state.redis = client
    try:
        yield
    finally:
        await client.aclose()


app = FastAPI(title="Kora Stay AI Service", version="1.0.0", lifespan=lifespan)


@app.get("/health/live", include_in_schema=False)
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", include_in_schema=False)
async def ready() -> JSONResponse:
    try:
        await app.state.redis.ping()
    except redis.RedisError as exc:
        logger.error("Redis readiness check failed", exc_info=exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service dependencies are unavailable",
        ) from exc
    return JSONResponse({"status": "ok", "redis": "ok"})


@app.get("/internal/health", dependencies=[Depends(require_internal_service_token)])
async def internal_health() -> dict[str, str]:
    return {"status": "ok"}
