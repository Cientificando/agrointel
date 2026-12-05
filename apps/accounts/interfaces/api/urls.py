from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ConsentViewSet, MeView, OtpRequestView, OtpVerifyView, RegisterView

router = SimpleRouter()
router.register("consents", ConsentViewSet, basename="consent")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("me/", MeView.as_view(), name="me"),
    path("otp/request/", OtpRequestView.as_view(), name="otp-request"),
    path("otp/verify/", OtpVerifyView.as_view(), name="otp-verify"),
    *router.urls,
]
