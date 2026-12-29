from ninja import NinjaAPI

from apps.accounts.api import router as auth_router
from apps.common.api import router as health_router
from apps.memberships.api import router as memberships_router
from apps.rooms.api import router as rooms_router

api = NinjaAPI(title="Kora Stay API", version="1.0.0", csrf=True)
api.add_router("health/", health_router)
api.add_router("auth/", auth_router)
api.add_router("memberships/", memberships_router)
api.add_router("", rooms_router)
