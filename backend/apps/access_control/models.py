from django.db import models

from apps.tenants.models import TenantOwnedModel


class Permission(models.Model):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self) -> str:
        return self.code


class Role(TenantOwnedModel):
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="roles")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["hotel", "name"], name="access_role_hotel_name_unique"),
        ]

    def __str__(self) -> str:
        return f"{self.hotel.name}: {self.name}"


class MembershipRole(models.Model):
    membership = models.ForeignKey(
        "memberships.HotelMembership",
        on_delete=models.CASCADE,
        related_name="membership_roles",
    )
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="membership_links")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["membership", "role"], name="access_membership_role_unique"),
        ]
