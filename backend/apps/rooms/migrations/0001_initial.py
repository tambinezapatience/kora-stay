from decimal import Decimal

import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models
from django.db.models import F, Q


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("tenants", "0004_membership_user_policy"),
    ]

    operations = [
        migrations.CreateModel(
            name="RoomType",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=100)),
                ("description", models.TextField(blank=True)),
                ("max_occupancy", models.PositiveSmallIntegerField()),
                ("adult_capacity", models.PositiveSmallIntegerField()),
                ("child_capacity", models.PositiveSmallIntegerField(default=0)),
                ("bed_configuration", models.CharField(blank=True, max_length=300)),
                (
                    "base_price",
                    models.DecimalField(
                        decimal_places=2,
                        max_digits=12,
                        validators=[django.core.validators.MinValueValidator(Decimal("0.00"))],
                    ),
                ),
                ("currency", models.CharField(default="RWF", max_length=3)),
                ("amenities", models.JSONField(blank=True, default=list)),
                ("is_active", models.BooleanField(default=True)),
                ("hotel", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="+", to="tenants.hotel")),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Room",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "operational_status",
                    models.CharField(
                        choices=[
                            ("active", "Active"),
                            ("inactive", "Inactive"),
                            ("out_of_service", "Out of service"),
                            ("under_maintenance", "Under maintenance"),
                        ],
                        default="active",
                        max_length=24,
                    ),
                ),
                (
                    "housekeeping_status",
                    models.CharField(
                        choices=[
                            ("ready", "Ready"),
                            ("dirty", "Dirty"),
                            ("cleaning", "Cleaning"),
                            ("inspected", "Inspected"),
                        ],
                        default="dirty",
                        max_length=16,
                    ),
                ),
                ("number", models.CharField(max_length=30)),
                ("floor", models.CharField(blank=True, max_length=30)),
                ("branch", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rooms", to="tenants.branch")),
                ("hotel", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="+", to="tenants.hotel")),
                ("room_type", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rooms", to="rooms.roomtype")),
            ],
            options={"ordering": ["branch__name", "number"]},
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.UniqueConstraint(fields=("hotel", "name"), name="rooms_type_hotel_name_unique"),
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.CheckConstraint(condition=Q(max_occupancy__gt=0), name="rooms_type_max_positive"),
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.CheckConstraint(condition=Q(adult_capacity__gt=0), name="rooms_type_adults_positive"),
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.CheckConstraint(
                condition=Q(max_occupancy__gte=F("adult_capacity")),
                name="rooms_type_max_gte_adults",
            ),
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.CheckConstraint(condition=Q(base_price__gte=0), name="rooms_type_price_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="roomtype",
            constraint=models.CheckConstraint(
                condition=Q(currency__regex=r"^[A-Z]{3}$"),
                name="rooms_type_currency_iso",
            ),
        ),
        migrations.AddIndex(
            model_name="roomtype",
            index=models.Index(fields=["hotel", "is_active"], name="rooms_type_hotel_active_idx"),
        ),
        migrations.AddConstraint(
            model_name="room",
            constraint=models.UniqueConstraint(fields=("branch", "number"), name="rooms_branch_number_unique"),
        ),
        migrations.AddIndex(
            model_name="room",
            index=models.Index(
                fields=["hotel", "branch", "operational_status"],
                name="rooms_hotel_branch_status_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="room",
            index=models.Index(fields=["hotel", "room_type", "operational_status"], name="rooms_type_status_idx"),
        ),
    ]
