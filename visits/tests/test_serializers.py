from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from visits.constants import MAX_DUTIES_PER_VISIT
from visits.serializers import VisitDetailSerializer
from .factories import CaregiverFactory, DutyFactory, PatientFactory, VisitFactory


class VisitDetailSerializerTest(TestCase):
    def setUp(self):
        self.caregiver = CaregiverFactory()
        self.patient = PatientFactory()
        self.now = timezone.now()

    def _valid_data(self, **overrides):
        data = {
            "caregiver": self.caregiver.id,
            "patient": self.patient.id,
            "start_date_time": self.now.isoformat(),
            "end_date_time": (self.now + timedelta(hours=1)).isoformat(),
            "description": "Test",
        }
        data.update(overrides)
        return data

    def test_valid_data(self):
        serializer = VisitDetailSerializer(data=self._valid_data())
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_end_before_start(self):
        data = self._valid_data(
            end_date_time=(self.now - timedelta(hours=1)).isoformat()
        )
        serializer = VisitDetailSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("end_date_time", serializer.errors)

    def test_max_duties_exceeded(self):
        duties = DutyFactory.create_batch(MAX_DUTIES_PER_VISIT + 1)
        data = self._valid_data(
            duty_results=[
                {"duty_id": d.id, "status": "not_done"} for d in duties
            ]
        )
        serializer = VisitDetailSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("duty_results", serializer.errors)

    def test_max_duties_allowed(self):
        duties = DutyFactory.create_batch(MAX_DUTIES_PER_VISIT)
        data = self._valid_data(
            duty_results=[
                {"duty_id": d.id, "status": "not_done"} for d in duties
            ]
        )
        serializer = VisitDetailSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_caregiver_wrong_profile_type(self):
        data = self._valid_data(caregiver=self.patient.id)
        serializer = VisitDetailSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("caregiver", serializer.errors)

    def test_patient_wrong_profile_type(self):
        data = self._valid_data(patient=self.caregiver.id)
        serializer = VisitDetailSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("patient", serializer.errors)

    def test_patient_read_only_on_update(self):
        visit = VisitFactory(caregiver=self.caregiver, patient=self.patient)
        new_patient = PatientFactory()
        data = {"patient": new_patient.id, "description": "Updated"}
        serializer = VisitDetailSerializer(visit, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        updated = serializer.save()
        self.assertEqual(updated.patient.id, self.patient.id)
