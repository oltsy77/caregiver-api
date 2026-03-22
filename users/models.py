from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class ProfileType(models.TextChoices):
        PATIENT = "patient", "Patient"
        CAREGIVER = "caregiver", "Caregiver"

    profile_type = models.CharField(
        max_length=20,
        choices=ProfileType.choices,
    )

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_profile_type_display()})"
