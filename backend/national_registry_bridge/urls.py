from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RegistryProjectViewSet,
    PositiveNegativeRuleViewSet,
    MonitoringReportSubmissionViewSet,
    CorrespondingAdjustmentViewSet,
    WithdrawnExportView,
)

router = DefaultRouter()
router.register(r"projects", RegistryProjectViewSet, basename="registry-project")
router.register(r"rules", PositiveNegativeRuleViewSet, basename="positive-negative-rule")
router.register(r"submissions", MonitoringReportSubmissionViewSet, basename="monitoring-submission")
router.register(r"adjustments", CorrespondingAdjustmentViewSet, basename="corresponding-adjustment")

urlpatterns = [
    path("btr-summary/", WithdrawnExportView.as_view(), name="national-btr-summary"),
    path("aef-export/", WithdrawnExportView.as_view(), name="national-aef-export"),
    path("", include(router.urls)),
]
