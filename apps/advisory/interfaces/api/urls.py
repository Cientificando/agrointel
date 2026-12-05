from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import AskView, ConversationViewSet

router = SimpleRouter()
router.register("conversations", ConversationViewSet, basename="conversation")

urlpatterns = [path("ask/", AskView.as_view(), name="advisory-ask"), *router.urls]
