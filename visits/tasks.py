from celery import shared_task
from django.utils import timezone

from .models import Visit


@shared_task
def mark_missed_visits():
    updated = Visit.objects.active().filter(
        status=Visit.Status.SCHEDULED,
        end_date_time__lt=timezone.now(),
    ).update(status=Visit.Status.MISSED)
    return f"Marked {updated} visits as missed."
