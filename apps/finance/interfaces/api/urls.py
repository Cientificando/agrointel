from django.urls import path

from .views import MyAccessHistoryView, MyScoreView, PartnerScoreView

urlpatterns = [
    path("partners/farmers/<uuid:farmer_id>/score/", PartnerScoreView.as_view(), name="partner-score"),
    path("finance/my-score/", MyScoreView.as_view(), name="my-score"),
    path("finance/accesses/", MyAccessHistoryView.as_view(), name="my-accesses"),
]
