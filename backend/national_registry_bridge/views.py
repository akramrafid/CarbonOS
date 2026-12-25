import json
from functools import lru_cache

from django.conf import settings
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .aoi_overlap import AoiOverlapError, check_aoi_polygon_overlap
from .models import (
    CorrespondingAdjustment,
    MonitoringReportSubmission,
    PositiveNegativeRule,
    RegistryProject,
)
from .positive_negative_list import evaluate_and_update_project
from .serializers import (
    CorrespondingAdjustmentSerializer,
    MonitoringReportSubmissionSerializer,
    PositiveNegativeRuleSerializer,
    RegistryProjectSerializer,
)


@lru_cache(maxsize=1)
def _registry_capability():
    model = json.loads(settings.CAPABILITIES_FILE.read_text(encoding="utf-8"))
    return next(c for c in model["capabilities"] if c["id"] == "registry_submission")


def withdrawn():
    """Every registry, JCM, BTR, AEF and authorization output is withdrawn; stored records are kept."""
    c = _registry_capability()
    return Response(
        {"code": "WITHDRAWN", "capability": c["id"], "status": c["status"], "note": c["note_en"], "note_bn": c["note_bn"]},
        status=status.HTTP_410_GONE,
    )


def _is_operator(user) -> bool:
    return bool(user.is_staff or user.is_superuser)


def _resolve_user_org_id(request) -> str:
    """Tenant comes from the signed-in user, never from a header or the request body."""
    return f"user-{request.user.pk}"


class RegistryProjectViewSet(viewsets.ModelViewSet):
    """Draft project records owned by the signed-in user. Not entries in any official registry."""
    queryset = RegistryProject.objects.all()
    serializer_class = RegistryProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if _is_operator(self.request.user):
            return RegistryProject.objects.all()
        return RegistryProject.objects.filter(organization_id=_resolve_user_org_id(self.request))

    def _reject_overlap(self, serializer, exclude_id=None):
        polygon = serializer.validated_data.get("polygon_geojson")
        if not polygon:
            return
        # Only the own organization: an answer about others would tell where they work (P10, A5).
        org = serializer.instance.organization_id if serializer.instance else _resolve_user_org_id(self.request)
        own = RegistryProject.objects.filter(organization_id=org)
        try:
            check_aoi_polygon_overlap(polygon, own, exclude_project_id=exclude_id)
        except AoiOverlapError as err:
            raise ValidationError({"polygon_geojson": str(err)})
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            raise ValidationError({"polygon_geojson": "This is not a valid GeoJSON polygon."})

    def perform_create(self, serializer):
        self._reject_overlap(serializer)
        project = serializer.save(organization_id=_resolve_user_org_id(self.request), owner=self.request.user)
        evaluate_and_update_project(project)

    def perform_update(self, serializer):
        self._reject_overlap(serializer, exclude_id=serializer.instance.id)
        evaluate_and_update_project(serializer.save())

    @action(detail=True, methods=["post"], url_path="check-eligibility")
    def check_eligibility(self, request, pk=None):
        project = self.get_object()
        previous = project.eligibility_status
        return Response({
            "project_id": str(project.id),
            "project_name": project.project_name,
            "previous_eligibility": previous,
            "current_eligibility": evaluate_and_update_project(project),
            "basis": "Rules entered by an administrator. Not a decision by any government body.",
        })

    @action(detail=True, methods=["post"], url_path="submit-monitoring-report")
    def submit_monitoring_report(self, request, pk=None):
        self.get_object()
        return withdrawn()

    @action(detail=True, methods=["get"], url_path="jcm-export")
    def jcm_export(self, request, pk=None):
        self.get_object()
        return withdrawn()

    @action(detail=True, methods=["get"], url_path="btr-export")
    def btr_export(self, request, pk=None):
        self.get_object()
        return withdrawn()

    @action(detail=True, methods=["post"], url_path="record-loa")
    def record_loa(self, request, pk=None):
        self.get_object()
        return withdrawn()

    @action(detail=True, methods=["post"], url_path="revoke-loa")
    def revoke_loa(self, request, pk=None):
        self.get_object()
        return withdrawn()

    @action(detail=True, methods=["post"], url_path="cad-trust-sync")
    def cad_trust_sync(self, request, pk=None):
        self.get_object()
        return withdrawn()


class PositiveNegativeRuleViewSet(viewsets.ModelViewSet):
    """Eligibility rules typed in by an administrator. CarbonOS ships none."""
    queryset = PositiveNegativeRule.objects.all()
    serializer_class = PositiveNegativeRuleSerializer
    permission_classes = [permissions.IsAdminUser]


class MonitoringReportSubmissionViewSet(viewsets.ReadOnlyModelViewSet):
    """Old sandbox submissions, kept as history. None reached a registry."""
    queryset = MonitoringReportSubmission.objects.all()
    serializer_class = MonitoringReportSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if _is_operator(self.request.user):
            return MonitoringReportSubmission.objects.all()
        return MonitoringReportSubmission.objects.filter(
            registry_project__organization_id=_resolve_user_org_id(self.request))


class CorrespondingAdjustmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Old adjustment drafts, kept as history. No user can record an official adjustment here."""
    queryset = CorrespondingAdjustment.objects.all()
    serializer_class = CorrespondingAdjustmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if _is_operator(self.request.user):
            return CorrespondingAdjustment.objects.all()
        return CorrespondingAdjustment.objects.filter(
            monitoring_report_submission__registry_project__organization_id=_resolve_user_org_id(self.request))


class WithdrawnExportView(APIView):
    """National BTR summary and UNFCCC AEF export."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return withdrawn()
