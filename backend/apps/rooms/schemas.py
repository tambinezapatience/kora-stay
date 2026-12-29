from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RoomTypeIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""
    max_occupancy: int = Field(ge=1, le=50)
    adult_capacity: int = Field(ge=1, le=50)
    child_capacity: int = Field(default=0, ge=0, le=50)
    bed_configuration: str = Field(default="", max_length=300)
    base_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="RWF", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    amenities: list[str] = Field(default_factory=list, max_length=100)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Room type name cannot be blank")
        return value

    @field_validator("amenities")
    @classmethod
    def trim_amenities(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("Amenities cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def capacity_is_consistent(self):
        if self.max_occupancy > self.adult_capacity + self.child_capacity:
            raise ValueError("Maximum occupancy cannot exceed total adult and child capacity")
        if self.adult_capacity > self.max_occupancy:
            raise ValueError("Adult capacity cannot exceed maximum occupancy")
        return self


class RoomTypePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    max_occupancy: int | None = Field(default=None, ge=1, le=50)
    adult_capacity: int | None = Field(default=None, ge=1, le=50)
    child_capacity: int | None = Field(default=None, ge=0, le=50)
    bed_configuration: str | None = Field(default=None, max_length=300)
    base_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    amenities: list[str] | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hotel_id: int
    branch_id: int
    branch_name: str
    room_type_id: int
    room_type_name: str
    number: str
    floor: str
    operational_status: str
    housekeeping_status: str
    availability_status: str


class RoomTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hotel_id: int
    name: str
    description: str
    max_occupancy: int
    adult_capacity: int
    child_capacity: int
    bed_configuration: str
    base_price: Decimal
    currency: str
    amenities: list[str]
    is_active: bool


class RoomIn(BaseModel):
    branch_id: int = Field(gt=0)
    room_type_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=30)
    floor: str = Field(default="", max_length=30)
    operational_status: Literal["active", "inactive", "out_of_service", "under_maintenance"] = "active"
    housekeeping_status: Literal["ready", "dirty", "cleaning", "inspected"] = "dirty"

    @field_validator("number")
    @classmethod
    def trim_number(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Room number cannot be blank")
        return value


class RoomPatch(BaseModel):
    branch_id: int | None = Field(default=None, gt=0)
    room_type_id: int | None = Field(default=None, gt=0)
    number: str | None = Field(default=None, min_length=1, max_length=30)
    floor: str | None = Field(default=None, max_length=30)
    operational_status: Literal["active", "inactive", "out_of_service", "under_maintenance"] | None = None
    housekeeping_status: Literal["ready", "dirty", "cleaning", "inspected"] | None = None
