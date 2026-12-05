from rest_framework.routers import SimpleRouter

from .views import ListingViewSet, OfferViewSet, OrderViewSet

router = SimpleRouter()
router.register("listings", ListingViewSet, basename="listing")
router.register("offers", OfferViewSet, basename="offer")
router.register("orders", OrderViewSet, basename="order")

urlpatterns = router.urls
