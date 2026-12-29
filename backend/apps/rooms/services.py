from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from ninja.errors import HttpError

from apps.access_control.context import TenantContext, require_branch_access, require_permission
from apps.audit.services import record_audit
from apps.rooms.models import Room, RoomType
from apps.tenants.models import Branch


def _require_room_permission(request, code: str) -> TenantContext:
    return require_permission(request, code)


def list_room_types(request):
    context = _require_room_permission(request, "room_type.view")
    return RoomType.objects.filter(hotel_id=context.hotel_id)


@transaction.atomic
def create_room_type(request, payload):
    context = _require_room_permission(request, "room_type.manage")
    room_type = RoomType(
        hotel_id=context.hotel_id,
        name=payload.name,
        description=payload.description,
        max_occupancy=payload.max_occupancy,
        adult_capacity=payload.adult_capacity,
        child_capacity=payload.child_capacity,
        bed_configuration=payload.bed_configuration,
        base_price=payload.base_price,
        currency=payload.currency,
        amenities=payload.amenities,
        is_active=payload.is_active,
    )
    try:
        room_type.full_clean()
        room_type.save()
    except ValidationError as exc:
        if "__all__" in exc.error_dict:
            raise HttpError(409, "A room type with this name already exists") from exc
        raise HttpError(422, {"errors": exc.message_dict}) from exc
    except IntegrityError as exc:
        raise HttpError(409, "A room type with this name already exists") from exc
    record_audit(
        actor=request.user,
        hotel_id=context.hotel_id,
        action="room_type.created",
        resource_type="room_type",
        resource_id=room_type.pk,
    )
    return room_type


def _get_room_type(context: TenantContext, room_type_id: int) -> RoomType:
    room_type = RoomType.objects.filter(hotel_id=context.hotel_id, pk=room_type_id).first()
    if room_type is None:
        raise HttpError(404, "Room type not found")
    return room_type


def get_room_type(request, room_type_id: int) -> RoomType:
    context = _require_room_permission(request, "room_type.view")
    return _get_room_type(context, room_type_id)


@transaction.atomic
def update_room_type(request, room_type_id: int, changes: dict) -> RoomType:
    context = _require_room_permission(request, "room_type.manage")
    room_type = _get_room_type(context, room_type_id)
    changes = {key: value for key, value in changes.items() if value is not None}
    for key, value in changes.items():
        setattr(room_type, key, value)
    try:
        room_type.full_clean()
        room_type.save()
    except ValidationError as exc:
        if "__all__" in exc.error_dict:
            raise HttpError(409, "A room type with this name already exists") from exc
        raise HttpError(422, {"errors": exc.message_dict}) from exc
    except IntegrityError as exc:
        raise HttpError(409, "A room type with this name already exists") from exc
    record_audit(
        actor=request.user,
        hotel_id=context.hotel_id,
        action="room_type.updated",
        resource_type="room_type",
        resource_id=room_type.pk,
    )
    return room_type


def _validate_branch(context: TenantContext, branch_id: int) -> Branch:
    branch = Branch.objects.filter(hotel_id=context.hotel_id, pk=branch_id, is_active=True).first()
    if branch is None:
        raise HttpError(422, "Branch is not active or does not belong to this hotel")
    require_branch_access(context, branch.pk)
    return branch


def _get_room(context: TenantContext, room_id: int) -> Room:
    room = Room.objects.select_related("branch", "room_type").filter(
        hotel_id=context.hotel_id,
        pk=room_id,
    ).first()
    if room is None:
        raise HttpError(404, "Room not found")
    require_branch_access(context, room.branch_id)
    return room


def list_rooms(request, branch_id: int | None = None):
    context = _require_room_permission(request, "room.view")
    rooms = Room.objects.select_related("branch", "room_type").filter(hotel_id=context.hotel_id)
    if branch_id is not None:
        _validate_branch(context, branch_id)
        rooms = rooms.filter(branch_id=branch_id)
    elif context.branch_ids:
        rooms = rooms.filter(branch_id__in=context.branch_ids)
    return rooms


@transaction.atomic
def create_room(request, payload) -> Room:
    context = _require_room_permission(request, "room.manage")
    branch = _validate_branch(context, payload.branch_id)
    room_type = _get_room_type(context, payload.room_type_id)
    if not room_type.is_active:
        raise HttpError(422, "Room type is inactive")
    room = Room(
        hotel_id=context.hotel_id,
        branch=branch,
        room_type=room_type,
        number=payload.number,
        floor=payload.floor,
        operational_status=payload.operational_status,
        housekeeping_status=payload.housekeeping_status,
    )
    try:
        room.full_clean()
        room.save()
    except ValidationError as exc:
        if "__all__" in exc.error_dict:
            raise HttpError(409, "A room with this number already exists in the branch") from exc
        raise HttpError(422, {"errors": exc.message_dict}) from exc
    except IntegrityError as exc:
        raise HttpError(409, "A room with this number already exists in the branch") from exc
    record_audit(
        actor=request.user,
        hotel_id=context.hotel_id,
        action="room.created",
        resource_type="room",
        resource_id=room.pk,
    )
    return room


def get_room(request, room_id: int) -> Room:
    context = _require_room_permission(request, "room.view")
    return _get_room(context, room_id)


@transaction.atomic
def update_room(request, room_id: int, changes: dict) -> Room:
    context = _require_room_permission(request, "room.manage")
    room = _get_room(context, room_id)
    changes = {key: value for key, value in changes.items() if value is not None}
    if "branch_id" in changes:
        branch = _validate_branch(context, changes.pop("branch_id"))
        room.branch = branch
    if "room_type_id" in changes:
        room_type = _get_room_type(context, changes.pop("room_type_id"))
        if not room_type.is_active:
            raise HttpError(422, "Room type is inactive")
        room.room_type = room_type
    for key, value in changes.items():
        setattr(room, key, value)
    try:
        room.full_clean()
        room.save()
    except ValidationError as exc:
        if "__all__" in exc.error_dict:
            raise HttpError(409, "A room with this number already exists in the branch") from exc
        raise HttpError(422, {"errors": exc.message_dict}) from exc
    except IntegrityError as exc:
        raise HttpError(409, "A room with this number already exists in the branch") from exc
    record_audit(
        actor=request.user,
        hotel_id=context.hotel_id,
        action="room.updated",
        resource_type="room",
        resource_id=room.pk,
    )
    return room
