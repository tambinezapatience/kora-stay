from ninja import Router
from ninja.errors import HttpError

from apps.access_control.context import set_user_context
from apps.accounts.services import authenticated_user
from apps.memberships.models import HotelMembership

router = Router()


@router.get("mine")
def mine(request):
    user = authenticated_user(request)
    set_user_context(user.pk)
    memberships = (
        HotelMembership.objects.select_related("hotel")
        .filter(user=user, is_active=True)
        .order_by("hotel__name")
    )
    return [
        {
            "hotel_id": membership.hotel_id,
            "hotel_name": membership.hotel.name,
            "membership_id": membership.pk,
        }
        for membership in memberships
    ]


@router.post("active/{hotel_id}")
def activate(request, hotel_id: int):
    user = authenticated_user(request)
    set_user_context(user.pk)
    membership = HotelMembership.objects.filter(
        user=user,
        hotel_id=hotel_id,
        is_active=True,
        hotel__is_active=True,
    ).first()
    if membership is None:
        raise HttpError(403, "No active hotel membership")
    request.session["active_hotel_id"] = membership.hotel_id
    request.session.modified = True
    return {"hotel_id": membership.hotel_id, "hotel_name": membership.hotel.name}
