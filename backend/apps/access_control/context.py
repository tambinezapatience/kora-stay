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
    user_id: int


def clear_tenant_context() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.hotel_id', '', true)")
        cursor.execute("SELECT set_config('app.membership_id', '', true)")
        cursor.execute("SELECT set_config('app.user_id', '', true)")


def set_user_context(user_id: int) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.user_id', %s, true)", [str(user_id)])


def set_tenant_context(context: TenantContext) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.hotel_id', %s, true)",
            [str(context.hotel_id)],
        )
        cursor.execute(
            "SELECT set_config('app.membership_id', %s, true)",
            [str(context.membership_id)],
        )
        cursor.execute(
            "SELECT set_config('app.user_id', %s, true)",
            [str(context.user_id)],
        )


def resolve_tenant_context(request: HttpRequest) -> TenantContext:
    if not request.user.is_authenticated:
        raise HttpError(401, "Authentication is required")
    set_user_context(request.user.pk)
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
    context = TenantContext(
        hotel_id=membership.hotel_id,
        membership_id=membership.pk,
        branch_ids=(),
        user_id=request.user.pk,
    )
    set_tenant_context(context)
    branch_ids = tuple(
        membership.branch_restrictions.filter(branch__is_active=True).values_list("branch_id", flat=True)
    )
    return TenantContext(
        hotel_id=membership.hotel_id,
        membership_id=membership.pk,
        branch_ids=branch_ids,
        user_id=request.user.pk,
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


def require_branch_access(context: TenantContext, branch_id: int) -> None:
    if context.branch_ids and branch_id not in context.branch_ids:
        raise HttpError(403, "Branch access is not permitted")
