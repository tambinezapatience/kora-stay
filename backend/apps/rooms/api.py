from ninja import Query, Router

from apps.rooms import services
from apps.rooms.schemas import RoomIn, RoomOut, RoomPatch, RoomTypeIn, RoomTypeOut, RoomTypePatch

router = Router()


@router.get("room-types", response=list[RoomTypeOut], auth=None)
def room_types(request, limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    return services.list_room_types(request)[offset : offset + limit]


@router.post("room-types", response={201: RoomTypeOut}, auth=None)
def create_room_type(request, payload: RoomTypeIn):
    return 201, services.create_room_type(request, payload)


@router.get("room-types/{room_type_id}", response=RoomTypeOut, auth=None)
def get_room_type(request, room_type_id: int):
    return services.get_room_type(request, room_type_id)


@router.patch("room-types/{room_type_id}", response=RoomTypeOut, auth=None)
def update_room_type(request, room_type_id: int, payload: RoomTypePatch):
    return services.update_room_type(request, room_type_id, payload.model_dump(exclude_unset=True))


@router.get("rooms", response=list[RoomOut], auth=None)
def rooms(
    request,
    branch_id: int | None = None,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return services.list_rooms(request, branch_id)[offset : offset + limit]


@router.post("rooms", response={201: RoomOut}, auth=None)
def create_room(request, payload: RoomIn):
    return 201, services.create_room(request, payload)


@router.get("rooms/{room_id}", response=RoomOut, auth=None)
def get_room(request, room_id: int):
    return services.get_room(request, room_id)


@router.patch("rooms/{room_id}", response=RoomOut, auth=None)
def update_room(request, room_id: int, payload: RoomPatch):
    return services.update_room(request, room_id, payload.model_dump(exclude_unset=True))
