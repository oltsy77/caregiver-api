from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from visits.models import DutyResult, Visit
from .factories import (
    CaregiverFactory, DutyFactory, DutyResultFactory,
    PatientFactory, VisitFactory,
)


class VisitViewSetTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.caregiver = CaregiverFactory()
        self.patient = PatientFactory()
        self.client.force_authenticate(user=self.caregiver)
        self.now = timezone.now()

    def _visit_data(self, **overrides):
        data = {
            "caregiver": self.caregiver.id,
            "patient": self.patient.id,
            "start_date_time": self.now.isoformat(),
            "end_date_time": (self.now + timedelta(hours=1)).isoformat(),
            "description": "Test visit",
        }
        data.update(overrides)
        return data

    # --- Auth ---

    def test_list_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/visits/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- List ---

    def test_list_visits(self):
        VisitFactory.create_batch(3, caregiver=self.caregiver, patient=self.patient)
        response = self.client.get("/api/visits/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

    def test_list_excludes_soft_deleted(self):
        VisitFactory(caregiver=self.caregiver, patient=self.patient, is_deleted=True)
        VisitFactory(caregiver=self.caregiver, patient=self.patient)
        response = self.client.get("/api/visits/")
        self.assertEqual(response.data["count"], 1)

    # --- Create ---

    def test_create_visit(self):
        response = self.client.post("/api/visits/", self._visit_data(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["number"], "0001")

    def test_create_visit_with_duties(self):
        duties = DutyFactory.create_batch(2)
        data = self._visit_data(
            duty_results=[
                {"duty_id": duties[0].id, "status": "not_done"},
                {"duty_id": duties[1].id, "status": "done"},
            ]
        )
        response = self.client.post("/api/visits/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["duty_results"]), 2)

    # --- Retrieve ---

    def test_retrieve_visit(self):
        visit = VisitFactory(caregiver=self.caregiver, patient=self.patient)
        response = self.client.get(f"/api/visits/{visit.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["number"], visit.number)

    # --- Update ---

    def test_update_visit(self):
        visit = VisitFactory(caregiver=self.caregiver, patient=self.patient)
        data = {"description": "Updated description"}
        response = self.client.patch(f"/api/visits/{visit.id}/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["description"], "Updated description")

    def test_update_visit_duty_results(self):
        visit = VisitFactory(caregiver=self.caregiver, patient=self.patient)
        duty = DutyFactory()
        data = {"duty_results": [{"duty_id": duty.id, "status": "done"}]}
        response = self.client.patch(f"/api/visits/{visit.id}/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["duty_results"]), 1)
        self.assertEqual(response.data["duty_results"][0]["status"], "done")

    # --- Delete ---

    def test_delete_completed_visit_returns_400(self):
        visit = VisitFactory(
            caregiver=self.caregiver,
            patient=self.patient,
            status=Visit.Status.COMPLETED,
        )
        response = self.client.delete(f"/api/visits/{visit.id}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_soft_deletes(self):
        visit = VisitFactory(caregiver=self.caregiver, patient=self.patient)
        response = self.client.delete(f"/api/visits/{visit.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        visit.refresh_from_db()
        self.assertTrue(visit.is_deleted)

    # --- Filters ---

    def test_filter_by_status(self):
        VisitFactory(caregiver=self.caregiver, patient=self.patient, status=Visit.Status.SCHEDULED)
        VisitFactory(caregiver=self.caregiver, patient=self.patient, status=Visit.Status.COMPLETED)
        response = self.client.get("/api/visits/?status=scheduled")
        self.assertEqual(response.data["count"], 1)

    def test_filter_by_caregiver(self):
        other_caregiver = CaregiverFactory()
        VisitFactory(caregiver=self.caregiver, patient=self.patient)
        VisitFactory(caregiver=other_caregiver, patient=self.patient)
        response = self.client.get(f"/api/visits/?caregiver={self.caregiver.id}")
        self.assertEqual(response.data["count"], 1)

    def test_filter_by_patient(self):
        other_patient = PatientFactory()
        VisitFactory(caregiver=self.caregiver, patient=self.patient)
        VisitFactory(caregiver=self.caregiver, patient=other_patient)
        response = self.client.get(f"/api/visits/?patient={self.patient.id}")
        self.assertEqual(response.data["count"], 1)

    def test_filter_by_date_range(self):
        VisitFactory(
            caregiver=self.caregiver, patient=self.patient,
            start_date_time=self.now - timedelta(days=5),
            end_date_time=self.now - timedelta(days=5) + timedelta(hours=1),
        )
        VisitFactory(
            caregiver=self.caregiver, patient=self.patient,
            start_date_time=self.now,
            end_date_time=self.now + timedelta(hours=1),
        )
        date_from = (self.now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
        response = self.client.get(f"/api/visits/?start_date_from={date_from}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    # --- Pagination ---

    def test_pagination(self):
        VisitFactory.create_batch(25, caregiver=self.caregiver, patient=self.patient)
        response = self.client.get("/api/visits/")
        self.assertEqual(len(response.data["results"]), 20)

    def test_pagination_max_limit(self):
        VisitFactory.create_batch(120, caregiver=self.caregiver, patient=self.patient)
        response = self.client.get("/api/visits/?limit=200")
        self.assertEqual(len(response.data["results"]), 100)

    # --- Ordering ---

    def test_ordering(self):
        v1 = VisitFactory(
            caregiver=self.caregiver, patient=self.patient,
            start_date_time=self.now - timedelta(days=1),
            end_date_time=self.now,
        )
        v2 = VisitFactory(
            caregiver=self.caregiver, patient=self.patient,
            start_date_time=self.now,
            end_date_time=self.now + timedelta(hours=1),
        )
        response = self.client.get("/api/visits/?ordering=start_date_time")
        results = response.data["results"]
        self.assertEqual(results[0]["id"], v1.id)
        self.assertEqual(results[1]["id"], v2.id)

    # --- Unfinished stats ---

    def test_unfinished_stats(self):
        visit = VisitFactory(
            caregiver=self.caregiver, patient=self.patient,
            status=Visit.Status.SCHEDULED,
        )
        duty = DutyFactory()
        DutyResultFactory(visit=visit, duty=duty, status=DutyResult.Status.NOT_DONE)

        response = self.client.get(
            f"/api/visits/unfinished/?caregiver_id={self.caregiver.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unfinished_visits"], 1)
        self.assertEqual(response.data["unfinished_duties"], 1)

    def test_unfinished_without_caregiver_id(self):
        response = self.client.get("/api/visits/unfinished/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
