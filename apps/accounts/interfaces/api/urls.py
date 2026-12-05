from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ConsentViewSet, MeView, RegisterView

router = SimpleRouter()
router.register("consents", ConsentViewSet, basename="consent")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("me/", MeView.as_view(), name="me"),
    *router.urls,
]
