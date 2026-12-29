from django.db import models
from django.utils import timezone


class TenantOwnedModel(models.Model):
    hotel = models.ForeignKey("tenants.Hotel", on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Hotel(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    is_active = models.BooleanField(default=True)
    timezone_name = models.CharField(max_length=64, default="Africa/Kigali")
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Branch(TenantOwnedModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=30)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["hotel", "code"], name="tenants_branch_hotel_code_unique"),
        ]

    def __str__(self) -> str:
        return f"{self.hotel.name} / {self.name}"
