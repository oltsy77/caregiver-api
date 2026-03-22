from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from visits.constants import VISIT_NUMBER_LENGTH
from visits.models import DutyResult, Visit
from visits.tasks import mark_missed_visits
from .factories import CaregiverFactory, DutyResultFactory, VisitFactory


class VisitModelTest(TestCase):
    def test_auto_number_generation(self):
        visit = VisitFactory()
        self.assertEqual(visit.number, "0001")

        visit2 = VisitFactory()
        self.assertEqual(visit2.number, "0002")

    def test_number_leading_zeros(self):
        visit = VisitFactory()
        self.assertEqual(len(visit.number), VISIT_NUMBER_LENGTH)

    def test_soft_delete(self):
        visit = VisitFactory()
        visit.is_deleted = True
        visit.save(update_fields=["is_deleted"])

        self.assertTrue(visit.is_deleted)
        self.assertEqual(Visit.objects.active().count(), 0)
        self.assertEqual(Visit.objects.count(), 1)

    def test_queryset_unfinished(self):
        VisitFactory(status=Visit.Status.SCHEDULED)
        VisitFactory(status=Visit.Status.IN_PROGRESS)
        VisitFactory(status=Visit.Status.COMPLETED)
        VisitFactory(status=Visit.Status.CANCELED)
        VisitFactory(status=Visit.Status.MISSED)

        self.assertEqual(Visit.objects.unfinished().count(), 2)

    def test_queryset_for_caregiver(self):
        caregiver = CaregiverFactory()
        VisitFactory(caregiver=caregiver)
        VisitFactory()  # different caregiver

        self.assertEqual(Visit.objects.for_caregiver(caregiver.id).count(), 1)

    def test_str(self):
        visit = VisitFactory()
        self.assertEqual(str(visit), f"Visit {visit.number}")


class DutyResultModelTest(TestCase):
    def test_unique_duty_per_visit(self):
        duty_result = DutyResultFactory()
        with self.assertRaises(Exception):
            DutyResultFactory(visit=duty_result.visit, duty=duty_result.duty)

    def test_default_status_not_done(self):
        duty_result = DutyResultFactory()
        self.assertEqual(duty_result.status, DutyResult.Status.NOT_DONE)


class MarkMissedVisitsTaskTest(TestCase):
    def test_marks_overdue_scheduled_as_missed(self):
        past = timezone.now() - timedelta(hours=2)
        visit = VisitFactory(
            start_date_time=past - timedelta(hours=1),
            end_date_time=past,
            status=Visit.Status.SCHEDULED,
        )
        mark_missed_visits()
        visit.refresh_from_db()
        self.assertEqual(visit.status, Visit.Status.MISSED)

    def test_does_not_mark_future_scheduled(self):
        future = timezone.now() + timedelta(hours=2)
        visit = VisitFactory(
            start_date_time=future,
            end_date_time=future + timedelta(hours=1),
            status=Visit.Status.SCHEDULED,
        )
        mark_missed_visits()
        visit.refresh_from_db()
        self.assertEqual(visit.status, Visit.Status.SCHEDULED)

    def test_does_not_mark_completed(self):
        past = timezone.now() - timedelta(hours=2)
        visit = VisitFactory(
            start_date_time=past - timedelta(hours=1),
            end_date_time=past,
            status=Visit.Status.COMPLETED,
        )
        mark_missed_visits()
        visit.refresh_from_db()
        self.assertEqual(visit.status, Visit.Status.COMPLETED)
