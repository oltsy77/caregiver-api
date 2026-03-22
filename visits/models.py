from django.conf import settings
from django.db import models, transaction

from users.models import User
from .constants import VISIT_NUMBER_LENGTH


class Duty(models.Model):
    """Managed via Admin Panel only."""

    name = models.CharField(max_length=255)
    duration = models.DurationField(help_text="Expected duration of the duty")

    class Meta:
        verbose_name_plural = "duties"
        ordering = ["name"]

    def __str__(self):
        return self.name


class VisitQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)

    def unfinished(self):
        return self.active().exclude(status__in=Visit.Status.finished_statuses())

    def for_caregiver(self, caregiver_id):
        return self.filter(caregiver_id=caregiver_id)


class Visit(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELED = "canceled", "Canceled"
        MISSED = "missed", "Missed"

        @classmethod
        def finished_statuses(cls):
            return (cls.COMPLETED, cls.CANCELED, cls.MISSED)

    number = models.CharField(max_length=10, unique=True, editable=False)
    caregiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="caregiver_visits",
        limit_choices_to={"profile_type": User.ProfileType.CAREGIVER},
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="patient_visits",
        limit_choices_to={"profile_type": User.ProfileType.PATIENT},
    )
    start_date_time = models.DateTimeField()
    end_date_time = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    duties = models.ManyToManyField(Duty, through="DutyResult", blank=True)
    description = models.TextField(max_length=500, blank=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = VisitQuerySet.as_manager()

    class Meta:
        ordering = ["-start_date_time"]

    def __str__(self):
        return f"Visit {self.number}"

    def save(self, *args, **kwargs):
        if not self.number:
            # Lock the last row to prevent concurrent inserts generating the same number
            with transaction.atomic():
                last = (
                    Visit.objects.select_for_update()
                    .order_by("-id")
                    .values_list("number", flat=True)
                    .first()
                )
                next_num = int(last) + 1 if last else 1
                self.number = str(next_num).zfill(VISIT_NUMBER_LENGTH)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class DutyResult(models.Model):
    class Status(models.TextChoices):
        DONE = "done", "Done"
        NOT_DONE = "not_done", "Not Done"

    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name="duty_results")
    duty = models.ForeignKey(Duty, on_delete=models.PROTECT, related_name="duty_results")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NOT_DONE,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["visit", "duty"], name="unique_visit_duty"),
        ]

    def __str__(self):
        return f"{self.duty.name} - {self.get_status_display()}"
