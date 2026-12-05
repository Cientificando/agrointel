from rest_framework.routers import SimpleRouter

from .views import ActivityViewSet, SeasonViewSet

router = SimpleRouter()
router.register("activities", ActivityViewSet, basename="activity")
router.register("", SeasonViewSet, basename="season")

urlpatterns = router.urls
