from django.contrib import admin
from .models import Diagnosis, RejectedTelemetry, WeatherRiskSnapshot

@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ('id', 'owner', 'species', 'disease', 'confidence', 'severity', 'needs_agronomist_review', 'carbon_asset_risk', 'created_at')
    list_filter = ('needs_agronomist_review', 'carbon_asset_risk', 'species', 'severity')
    search_fields = ('field_id', 'disease')
    list_editable = ('needs_agronomist_review',) # Allows quick toggle by agronomist

@admin.register(WeatherRiskSnapshot)
class WeatherRiskSnapshotAdmin(admin.ModelAdmin):
    list_display = ('field_id', 'species', 'disease_risk_type', 'risk_index', 'valid_until', 'created_at')
    list_filter = ('species', 'disease_risk_type')


@admin.register(RejectedTelemetry)
class RejectedTelemetryAdmin(admin.ModelAdmin):
    """Evidence of refused readings: staff may look, nobody edits."""
    list_display = ('received_at', 'owner', 'reasons')
    readonly_fields = ('id', 'owner', 'received_at', 'reasons', 'received')

    def has_add_permission(self, request):
        return False

    has_change_permission = has_delete_permission = lambda self, request, obj=None: False
