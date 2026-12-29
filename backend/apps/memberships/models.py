from django.conf import settings
from django.db import models

from apps.tenants.models import TenantOwnedModel


class HotelMembership(TenantOwnedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hotel_memberships")
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["hotel", "user"], name="memberships_hotel_user_unique"),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} - {self.hotel.name}"


class BranchRestriction(models.Model):
    membership = models.ForeignKey(
        HotelMembership,
        on_delete=models.CASCADE,
        related_name="branch_restrictions",
    )
    branch = models.ForeignKey("tenants.Branch", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["membership", "branch"],
                name="memberships_restricted_branch_unique",
            ),
        ]
