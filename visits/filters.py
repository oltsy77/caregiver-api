from django_filters import FilterSet, CharFilter, NumberFilter, DateTimeFilter

from .models import Visit


class VisitFilter(FilterSet):
    status = CharFilter(field_name="status")
    caregiver = NumberFilter(field_name="caregiver_id")
    patient = NumberFilter(field_name="patient_id")
    start_date_from = DateTimeFilter(field_name="start_date_time", lookup_expr="gte")
    start_date_to = DateTimeFilter(field_name="start_date_time", lookup_expr="lte")

    class Meta:
        model = Visit
        fields = ["status", "caregiver", "patient"]
