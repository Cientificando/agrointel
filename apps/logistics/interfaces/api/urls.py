from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import CarrierProfileView, FreightProposalViewSet, FreightRequestViewSet, RoutesView

router = SimpleRouter()
router.register("requests", FreightRequestViewSet, basename="freight-request")
router.register("proposals", FreightProposalViewSet, basename="freight-proposal")

urlpatterns = [
    path("routes/", RoutesView.as_view(), name="freight-routes"),
    path("carrier/", CarrierProfileView.as_view(), name="carrier-profile"),
    *router.urls,
]
