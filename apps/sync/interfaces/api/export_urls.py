from django.urls import path
from rest_framework.routers import SimpleRouter

from .export_views import DataExportDownloadView, DataExportViewSet

router = SimpleRouter()
router.register("", DataExportViewSet, basename="data-export")

urlpatterns = [
    path("download/<str:token>/", DataExportDownloadView.as_view(), name="data-export-download"),
    *router.urls,
]
