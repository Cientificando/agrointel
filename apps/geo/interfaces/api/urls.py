from rest_framework.routers import SimpleRouter

from .views import MunicipalityViewSet, ProvinceViewSet

router = SimpleRouter()
router.register("provinces", ProvinceViewSet)
router.register("municipalities", MunicipalityViewSet)

urlpatterns = router.urls
