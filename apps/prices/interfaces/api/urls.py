from rest_framework.routers import SimpleRouter

from .views import PricePointViewSet

router = SimpleRouter()
router.register("", PricePointViewSet, basename="price")

urlpatterns = router.urls
