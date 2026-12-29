from unittest.mock import patch

from django.test import RequestFactory
from ninja.errors import HttpError

from apps.access_control.context import TenantContext, require_permission
from apps.accounts.models import User


def test_permission_check_denies_user_without_tenant_membership():
    request = RequestFactory().get("/api/test")
    request.user = User(pk=101, email="employee@example.test", full_name="Employee")
    request.session = {"active_hotel_id": 99}

    with patch(
        "apps.access_control.context.resolve_tenant_context",
        side_effect=HttpError(403, "No active membership"),
    ):
        try:
            require_permission(request, "hotel.manage")
        except HttpError as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError("Permission check unexpectedly allowed access")


def test_tenant_context_is_immutable():
    context = TenantContext(hotel_id=1, membership_id=2, branch_ids=(3, 4))

    try:
        context.hotel_id = 9
    except Exception as exc:
        assert isinstance(exc, Exception)
    else:
        raise AssertionError("TenantContext should be frozen")
