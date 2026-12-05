from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import AlertViewSet, ForecastView

router = SimpleRouter()
router.register("alerts", AlertViewSet, basename="alert")

urlpatterns = [path("forecast/", ForecastView.as_view(), name="forecast"), *router.urls]
