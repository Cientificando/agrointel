from rest_framework.routers import SimpleRouter

from .views import DiagnosisViewSet, PestViewSet

router = SimpleRouter()
router.register("pests", PestViewSet)
router.register("", DiagnosisViewSet, basename="diagnosis")

urlpatterns = router.urls
