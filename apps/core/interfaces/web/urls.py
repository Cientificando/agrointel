"""Rotas da interface web (F1.8). Caminhos em português; nomes no namespace `web`."""

from django.contrib.auth.views import LogoutView
from django.urls import path

from apps.accounts.interfaces.web import views as accounts
from apps.advisory.interfaces.web import views as advisory
from apps.diagnosis.interfaces.web import views as diagnosis
from apps.farms.interfaces.web import views as farms
from apps.marketplace.interfaces.web import trace_views
from apps.marketplace.interfaces.web import views as market
from apps.messaging.interfaces.web import views as messaging
from apps.prices.interfaces.web import views as prices
from apps.seasons.interfaces.web import views as seasons

from . import views

app_name = "web"

urlpatterns = [
    path("", views.landing, name="home"),
    path("inicio/", views.dashboard, name="dashboard"),
    path("entrar/", accounts.PhoneLoginView.as_view(), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("registar/", accounts.register, name="register"),
    path("conta/", accounts.account, name="account"),
    path("conta/verificar/", accounts.otp, name="otp"),
    path("conta/consentimentos/<uuid:pk>/revogar/", accounts.revoke_consent, name="consent-revoke"),
    path("campo/", farms.farm_list, name="farm-list"),
    path("campo/<uuid:pk>/", farms.farm_detail, name="farm-detail"),
    path("campo/parcelas/<uuid:plot_pk>/campanhas/nova/", seasons.season_create, name="season-create"),
    path("campo/campanhas/<uuid:pk>/", seasons.season_detail, name="season-detail"),
    path("diagnostico/", diagnosis.diagnosis_home, name="diagnosis"),
    path("diagnostico/fila/", diagnosis.review_queue, name="review-queue"),
    path("diagnostico/<uuid:pk>/rever/", diagnosis.review, name="review"),
    path("mercado/", market.market, name="market"),
    path("mercado/meus/", market.my_listings, name="my-listings"),
    path("mercado/encomendas/", market.orders, name="orders"),
    path("mercado/propostas/<uuid:pk>/<str:decision>/", market.offer_decision, name="offer-decision"),
    path("mercado/encomendas/<uuid:pk>/<str:action>/", market.order_action, name="order-action"),
    path("mercado/<uuid:pk>/", market.listing_detail, name="listing-detail"),
    path("rastreio/<str:code>/", trace_views.trace_page, name="trace"),
    path("rastreio/<str:code>/qr.svg", trace_views.trace_qr, name="trace-qr"),
    path("precos/", prices.prices, name="prices"),
    path("assistente/", advisory.assistant, name="assistant"),
    path("assistente/<uuid:pk>/", advisory.assistant, name="assistant-conversation"),
    path("notificacoes/", messaging.notifications, name="notifications"),
    path("notificacoes/lidas/", messaging.mark_all_read, name="notifications-read-all"),
    path("notificacoes/<uuid:pk>/lida/", messaging.mark_read, name="notification-read"),
]
