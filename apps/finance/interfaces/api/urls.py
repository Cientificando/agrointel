from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    InsurancePolicyViewSet,
    InsuranceProductViewSet,
    LoanApplicationViewSet,
    MyAccessHistoryView,
    MyScoreView,
    PartnerClaimViewSet,
    PartnerInsuranceProductViewSet,
    PartnerLoanViewSet,
    PartnerScoreView,
)

router = SimpleRouter()
router.register("finance/loans", LoanApplicationViewSet, basename="loan")
router.register("partners/loans", PartnerLoanViewSet, basename="partner-loan")
router.register("insurance/products", InsuranceProductViewSet, basename="insurance-product")
router.register("insurance/policies", InsurancePolicyViewSet, basename="insurance-policy")
router.register("partners/insurance/products", PartnerInsuranceProductViewSet, basename="partner-insurance-product")
router.register("partners/insurance/claims", PartnerClaimViewSet, basename="partner-insurance-claim")

urlpatterns = [
    path("partners/farmers/<uuid:farmer_id>/score/", PartnerScoreView.as_view(), name="partner-score"),
    path("finance/my-score/", MyScoreView.as_view(), name="my-score"),
    path("finance/accesses/", MyAccessHistoryView.as_view(), name="my-accesses"),
    *router.urls,
]
