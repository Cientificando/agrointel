from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import LoanApplicationViewSet, MyAccessHistoryView, MyScoreView, PartnerLoanViewSet, PartnerScoreView

router = SimpleRouter()
router.register("finance/loans", LoanApplicationViewSet, basename="loan")
router.register("partners/loans", PartnerLoanViewSet, basename="partner-loan")

urlpatterns = [
    path("partners/farmers/<uuid:farmer_id>/score/", PartnerScoreView.as_view(), name="partner-score"),
    path("finance/my-score/", MyScoreView.as_view(), name="my-score"),
    path("finance/accesses/", MyAccessHistoryView.as_view(), name="my-accesses"),
    *router.urls,
]
