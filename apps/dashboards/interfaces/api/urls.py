from django.urls import path

from .views import BuyerDashboardView, CooperativeDashboardView, InstitutionalDashboardView

urlpatterns = [
    path("cooperative/", CooperativeDashboardView.as_view(), name="dashboard-cooperative"),
    path("buyer/", BuyerDashboardView.as_view(), name="dashboard-buyer"),
    path("institutional/", InstitutionalDashboardView.as_view(), name="dashboard-institutional"),
]
