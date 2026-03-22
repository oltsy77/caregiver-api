from django.contrib import admin

from .constants import MAX_DUTIES_PER_VISIT
from .models import Duty, DutyResult, Visit


class DutyResultInline(admin.TabularInline):
    model = DutyResult
    extra = 1
    max_num = MAX_DUTIES_PER_VISIT

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("duty")


@admin.register(Duty)
class DutyAdmin(admin.ModelAdmin):
    list_display = ["name", "duration"]
    search_fields = ["name"]


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ["number", "caregiver", "patient", "status", "start_date_time", "is_deleted"]
    list_select_related = ["caregiver", "patient"]
    list_filter = ["status", "is_deleted", "start_date_time"]
    search_fields = ["number", "caregiver__last_name", "patient__last_name"]
    readonly_fields = ["number", "created_at", "updated_at"]
    inlines = [DutyResultInline]
    date_hierarchy = "start_date_time"
