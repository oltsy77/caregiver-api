from django.db import transaction
from rest_framework import serializers

from users.models import User
from .constants import MAX_DUTIES_PER_VISIT
from .models import Duty, DutyResult, Visit


class DutyResultSerializer(serializers.ModelSerializer):
    duty_id = serializers.PrimaryKeyRelatedField(
        queryset=Duty.objects.all(), source="duty"
    )
    duty_name = serializers.CharField(source="duty.name", read_only=True)

    class Meta:
        model = DutyResult
        fields = ["id", "duty_id", "duty_name", "status"]
        read_only_fields = ["id"]


class VisitListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list, no nested duty_results to avoid N+1."""

    caregiver_name = serializers.CharField(source="caregiver.get_full_name", read_only=True)
    patient_name = serializers.CharField(source="patient.get_full_name", read_only=True)

    class Meta:
        model = Visit
        fields = [
            "id", "number", "caregiver", "caregiver_name",
            "patient", "patient_name",
            "start_date_time", "end_date_time",
            "status", "description",
        ]


class VisitDetailSerializer(serializers.ModelSerializer):
    duty_results = DutyResultSerializer(many=True, required=False)
    caregiver_name = serializers.CharField(source="caregiver.get_full_name", read_only=True)
    patient_name = serializers.CharField(source="patient.get_full_name", read_only=True)

    class Meta:
        model = Visit
        fields = [
            "id", "number", "caregiver", "caregiver_name",
            "patient", "patient_name",
            "start_date_time", "end_date_time",
            "status", "duty_results",
            "description", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "number", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # patient is read-only on update per requirements
        if self.instance is not None:
            self.fields["patient"].read_only = True

    def validate_duty_results(self, value):
        if len(value) > MAX_DUTIES_PER_VISIT:
            raise serializers.ValidationError(
                f"A visit cannot have more than {MAX_DUTIES_PER_VISIT} duties."
            )
        return value

    def validate(self, attrs):
        # Cross-field validation: time range, caregiver/patient profile types
        start = attrs.get("start_date_time", getattr(self.instance, "start_date_time", None))
        end = attrs.get("end_date_time", getattr(self.instance, "end_date_time", None))
        if start and end and end <= start:
            raise serializers.ValidationError(
                {"end_date_time": "End time must be after start time."}
            )

        caregiver = attrs.get("caregiver", getattr(self.instance, "caregiver", None))
        if caregiver and caregiver.profile_type != User.ProfileType.CAREGIVER:
            raise serializers.ValidationError(
                {"caregiver": "Selected user is not a caregiver."}
            )

        patient = attrs.get("patient", getattr(self.instance, "patient", None))
        if patient and patient.profile_type != User.ProfileType.PATIENT:
            raise serializers.ValidationError(
                {"patient": "Selected user is not a patient."}
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        duty_results_data = validated_data.pop("duty_results", [])
        visit = Visit.objects.create(**validated_data)
        if duty_results_data:
            DutyResult.objects.bulk_create(
                [DutyResult(visit=visit, **dr_data) for dr_data in duty_results_data]
            )
        return visit

    @transaction.atomic
    def update(self, instance, validated_data):
        duty_results_data = validated_data.pop("duty_results", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Replace duty_results wholesale: delete old, bulk-create new
        if duty_results_data is not None:
            instance.duty_results.all().delete()
            if duty_results_data:
                DutyResult.objects.bulk_create(
                    [DutyResult(visit=instance, **dr_data) for dr_data in duty_results_data]
                )

        return instance


