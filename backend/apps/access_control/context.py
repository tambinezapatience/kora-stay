from dataclasses import dataclass

from django.db import connection
from django.http import HttpRequest
from ninja.errors import HttpError

from apps.memberships.models import HotelMembership


@dataclass(frozen=True)
class TenantContext:
    hotel_id: int
    membership_id: int
    branch_ids: tuple[int, ...]


def clear_tenant_context() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.hotel_id', '', true)")
        cursor.execute("SELECT set_config('app.membership_id', '', true)")


def set_tenant_context(context: TenantContext) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.hotel_id', %s, false)",
            [str(context.hotel_id)],
        )
        cursor.execute(
            "SELECT set_config('app.membership_id', %s, false)",
            [str(context.membership_id)],
        )


def resolve_tenant_context(request: HttpRequest) -> TenantContext:
    if not request.user.is_authenticated:
        raise HttpError(401, "Authentication is required")
    hotel_id = request.session.get("active_hotel_id")
    if hotel_id is None:
        raise HttpError(403, "Select an active hotel membership")
    membership = (
        HotelMembership.objects.select_related("hotel")
        .filter(user=request.user, hotel_id=hotel_id, is_active=True)
        .first()
    )
    if membership is None:
        request.session.pop("active_hotel_id", None)
        raise HttpError(403, "No active membership for the requested hotel")
    branch_ids = tuple(
        membership.branch_restrictions.filter(branch__is_active=True).values_list("branch_id", flat=True)
    )
    return TenantContext(
        hotel_id=membership.hotel_id,
        membership_id=membership.pk,
        branch_ids=branch_ids,
    )


def require_permission(request: HttpRequest, permission_code: str) -> TenantContext:
    context = resolve_tenant_context(request)
    membership = HotelMembership.objects.prefetch_related(
        "membership_roles__role__permissions"
    ).get(pk=context.membership_id)
    permitted = any(
        permission.code == permission_code
        for link in membership.membership_roles.filter(role__is_active=True)
        for permission in link.role.permissions.all()
    )
    if not permitted:
        raise HttpError(403, f"Permission denied: {permission_code}")
    set_tenant_context(context)
    return context
