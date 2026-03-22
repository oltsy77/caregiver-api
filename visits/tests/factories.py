from datetime import timedelta

import factory
from django.utils import timezone

from users.models import User
from visits.models import Duty, DutyResult, Visit


class CaregiverFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"caregiver_{n}")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    profile_type = User.ProfileType.CAREGIVER


class PatientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"patient_{n}")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    profile_type = User.ProfileType.PATIENT


class DutyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Duty

    name = factory.Sequence(lambda n: f"Duty {n}")
    duration = timedelta(minutes=30)


class VisitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Visit

    caregiver = factory.SubFactory(CaregiverFactory)
    patient = factory.SubFactory(PatientFactory)
    start_date_time = factory.LazyFunction(timezone.now)
    end_date_time = factory.LazyAttribute(
        lambda obj: obj.start_date_time + timedelta(hours=1)
    )
    status = Visit.Status.SCHEDULED
    description = "Test visit"


class DutyResultFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = DutyResult

    visit = factory.SubFactory(VisitFactory)
    duty = factory.SubFactory(DutyFactory)
    status = DutyResult.Status.NOT_DONE
