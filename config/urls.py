from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.interfaces.api.views import ThrottledTokenObtainPairView
from apps.core.interfaces.views import health
from apps.messaging.interfaces.webhooks.whatsapp import WhatsAppWebhookView
from apps.payments.interfaces.webhooks.views import PaymentWebhookView
from apps.ussd.interfaces.api.views import ussd_webhook
from apps.ussd.interfaces.web.views import simulator as ussd_simulator

admin.site.site_header = "AgroIntel · Administração"
admin.site.site_title = "AgroIntel"
admin.site.index_title = "Painel de gestão"

api_v1: list[URLPattern | URLResolver] = [
    path("auth/token/", ThrottledTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("accounts/", include("apps.accounts.interfaces.api.urls")),
    path("geo/", include("apps.geo.interfaces.api.urls")),
    path("farms/", include("apps.farms.interfaces.api.urls")),
    path("seasons/", include("apps.seasons.interfaces.api.urls")),
    path("diagnosis/", include("apps.diagnosis.interfaces.api.urls")),
    path("marketplace/", include("apps.marketplace.interfaces.api.urls")),
    path("prices/", include("apps.prices.interfaces.api.urls")),
    path("notifications/", include("apps.messaging.interfaces.api.urls")),
    path("climate/", include("apps.climate.interfaces.api.urls")),
    path("sync/", include("apps.sync.interfaces.api.urls")),
    path("exports/", include("apps.sync.interfaces.api.export_urls")),
    path("advisory/", include("apps.advisory.interfaces.api.urls")),
    path("payments/", include("apps.payments.interfaces.api.urls")),
    path("subscriptions/", include("apps.subscriptions.interfaces.api.urls")),
    path("dashboards/", include("apps.dashboards.interfaces.api.urls")),
    path("", include("apps.finance.interfaces.api.urls")),
    path("logistics/", include("apps.logistics.interfaces.api.urls")),
]

urlpatterns = [
    path("", include("apps.core.interfaces.web.urls")),
    path("health/", health, name="health"),
    path("webhooks/whatsapp/", WhatsAppWebhookView.as_view(), name="whatsapp-webhook"),
    path("webhooks/payments/<str:provider>/", PaymentWebhookView.as_view(), name="payment-webhook"),
    path("webhooks/ussd/", ussd_webhook, name="ussd-webhook"),
    path("ussd/simulador/", ussd_simulator, name="ussd-simulator"),
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
