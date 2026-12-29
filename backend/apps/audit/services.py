from django.db import transaction

from apps.audit.models import AuditEvent


@transaction.atomic
def record_audit(*, actor, hotel, action, resource_type, resource_id="", result="success", correlation_id="", metadata=None):
    return AuditEvent.objects.create(
        actor=actor,
        hotel=hotel,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        result=result,
        correlation_id=correlation_id[:100],
        metadata=metadata or {},
    )
