from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from .filters import VisitFilter
from .models import DutyResult, Visit
from .pagination import VisitPagination
from .serializers import VisitDetailSerializer, VisitListSerializer


class VisitViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    pagination_class = VisitPagination
    filterset_class = VisitFilter
    ordering_fields = ["start_date_time", "end_date_time", "number", "status"]
    ordering = ["-start_date_time"]

    def get_queryset(self):
        qs = Visit.objects.active().select_related("caregiver", "patient")
        if self.action != "list":
            qs = qs.prefetch_related("duty_results__duty")
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return VisitListSerializer
        return VisitDetailSerializer

    def perform_destroy(self, instance):
        # Completed visits cannot be deleted per business rules; others are soft-deleted
        if instance.status == Visit.Status.COMPLETED:
            raise ValidationError("Completed visits cannot be deleted.")
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])

    @action(detail=False, methods=["get"], url_path="unfinished")
    def unfinished(self, request):
        """Return the count of unfinished visits and not-done duties for a given caregiver."""
        caregiver_id = request.query_params.get("caregiver_id")
        if not caregiver_id:
            raise ValidationError({"caregiver_id": "This query parameter is required."})

        visits = Visit.objects.unfinished().for_caregiver(caregiver_id)
        unfinished_duties = DutyResult.objects.filter(
            visit__in=visits, status=DutyResult.Status.NOT_DONE
        ).count()

        return Response({
            "unfinished_visits": visits.count(),
            "unfinished_duties": unfinished_duties,
        })
