import pytest
from pydantic import ValidationError

from apps.rooms.models import Room
from apps.rooms.schemas import RoomTypeIn


def test_room_type_rejects_inconsistent_capacity():
    with pytest.raises(ValidationError):
        RoomTypeIn(
            name="Family",
            max_occupancy=5,
            adult_capacity=2,
            child_capacity=2,
            base_price="100.00",
        )


def test_room_type_accepts_decimal_price_and_valid_capacity():
    room_type = RoomTypeIn(
        name="Family",
        max_occupancy=4,
        adult_capacity=2,
        child_capacity=2,
        base_price="100.00",
        amenities=[" Wi-Fi ", "Balcony"],
    )

    assert str(room_type.base_price) == "100.00"
    assert room_type.amenities == ["Wi-Fi", "Balcony"]


@pytest.mark.parametrize(
    ("operational_status", "housekeeping_status", "availability"),
    [
        ("active", "ready", "available"),
        ("active", "inspected", "available"),
        ("active", "dirty", "not_ready"),
        ("active", "cleaning", "not_ready"),
        ("inactive", "ready", "unavailable"),
        ("out_of_service", "ready", "unavailable"),
        ("under_maintenance", "ready", "unavailable"),
    ],
)
def test_room_availability_is_derived_from_operational_and_housekeeping_status(
    operational_status,
    housekeeping_status,
    availability,
):
    room = Room(operational_status=operational_status, housekeeping_status=housekeeping_status)

    assert room.availability_status == availability
