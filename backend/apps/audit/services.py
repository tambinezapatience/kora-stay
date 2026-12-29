from django.db import transaction

from apps.audit.models import AuditEvent


@transaction.atomic
def record_audit(
    *,
    actor,
    action,
    resource_type,
    hotel=None,
    hotel_id=None,
    resource_id="",
    result="success",
    correlation_id="",
    metadata=None,
):
    if hotel is not None and hotel_id is not None:
        raise ValueError("Provide hotel or hotel_id, not both")
    return AuditEvent.objects.create(
        actor=actor,
        hotel=hotel,
        hotel_id=hotel_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        result=result,
        correlation_id=correlation_id[:100],
        metadata=metadata or {},
    )
