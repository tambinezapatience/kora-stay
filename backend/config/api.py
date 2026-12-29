from ninja import NinjaAPI

from apps.common.api import router as health_router

api = NinjaAPI(title="Kora Stay API", version="1.0.0")
api.add_router("health/", health_router)
