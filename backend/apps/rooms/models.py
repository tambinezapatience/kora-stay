from django.core.exceptions import ValidationError
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.tenants.models import TenantOwnedModel


class RoomType(TenantOwnedModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    max_occupancy = models.PositiveSmallIntegerField()
    adult_capacity = models.PositiveSmallIntegerField()
    child_capacity = models.PositiveSmallIntegerField(default=0)
    bed_configuration = models.CharField(max_length=300, blank=True)
    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    currency = models.CharField(max_length=3, default="RWF")
    amenities = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["hotel", "name"], name="rooms_type_hotel_name_unique"),
            models.CheckConstraint(condition=Q(max_occupancy__gt=0), name="rooms_type_max_positive"),
            models.CheckConstraint(condition=Q(adult_capacity__gt=0), name="rooms_type_adults_positive"),
            models.CheckConstraint(condition=Q(max_occupancy__gte=F("adult_capacity")), name="rooms_type_max_gte_adults"),
            models.CheckConstraint(condition=Q(base_price__gte=0), name="rooms_type_price_nonnegative"),
            models.CheckConstraint(condition=Q(currency__regex=r"^[A-Z]{3}$"), name="rooms_type_currency_iso"),
        ]
        indexes = [models.Index(fields=["hotel", "is_active"], name="rooms_type_hotel_active_idx")]

    def clean(self):
        super().clean()
        if self.max_occupancy > self.adult_capacity + self.child_capacity:
            raise ValidationError(
                {"max_occupancy": "Maximum occupancy cannot exceed adult plus child capacity."}
            )
        if not isinstance(self.amenities, list) or not all(isinstance(item, str) for item in self.amenities):
            raise ValidationError({"amenities": "Amenities must be a list of strings."})

    def __str__(self) -> str:
        return f"{self.hotel.name}: {self.name}"


class Room(TenantOwnedModel):
    class OperationalStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        OUT_OF_SERVICE = "out_of_service", "Out of service"
        UNDER_MAINTENANCE = "under_maintenance", "Under maintenance"

    class HousekeepingStatus(models.TextChoices):
        READY = "ready", "Ready"
        DIRTY = "dirty", "Dirty"
        CLEANING = "cleaning", "Cleaning"
        INSPECTED = "inspected", "Inspected"

    branch = models.ForeignKey("tenants.Branch", on_delete=models.PROTECT, related_name="rooms")
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms")
    number = models.CharField(max_length=30)
    floor = models.CharField(max_length=30, blank=True)
    operational_status = models.CharField(
        max_length=24,
        choices=OperationalStatus.choices,
        default=OperationalStatus.ACTIVE,
    )
    housekeeping_status = models.CharField(
        max_length=16,
        choices=HousekeepingStatus.choices,
        default=HousekeepingStatus.DIRTY,
    )

    class Meta:
        ordering = ["branch__name", "number"]
        constraints = [
            models.UniqueConstraint(fields=["branch", "number"], name="rooms_branch_number_unique"),
        ]
        indexes = [
            models.Index(fields=["hotel", "branch", "operational_status"], name="rooms_hotel_branch_status_idx"),
            models.Index(fields=["hotel", "room_type", "operational_status"], name="rooms_type_status_idx"),
        ]

    @property
    def availability_status(self) -> str:
        if self.operational_status != self.OperationalStatus.ACTIVE:
            return "unavailable"
        if self.housekeeping_status not in {
            self.HousekeepingStatus.READY,
            self.HousekeepingStatus.INSPECTED,
        }:
            return "not_ready"
        return "available"

    @property
    def branch_name(self) -> str:
        return self.branch.name

    @property
    def room_type_name(self) -> str:
        return self.room_type.name

    def clean(self):
        super().clean()
        if self.branch_id and self.hotel_id and self.branch.hotel_id != self.hotel_id:
            raise ValidationError({"branch": "Branch must belong to the same hotel as the room."})
        if self.room_type_id and self.hotel_id and self.room_type.hotel_id != self.hotel_id:
            raise ValidationError({"room_type": "Room type must belong to the same hotel as the room."})

    def __str__(self) -> str:
        return f"{self.branch.name} / {self.number}"
