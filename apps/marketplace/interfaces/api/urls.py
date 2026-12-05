from rest_framework.routers import SimpleRouter

from .group_buying import InputRequestViewSet
from .views import ListingViewSet, OfferViewSet, OrderViewSet

router = SimpleRouter()
router.register("listings", ListingViewSet, basename="listing")
router.register("offers", OfferViewSet, basename="offer")
router.register("orders", OrderViewSet, basename="order")
router.register("input-requests", InputRequestViewSet, basename="input-request")

urlpatterns = router.urls
