"""Configuração base partilhada por todos os ambientes.

Os valores sensíveis vêm sempre de variáveis de ambiente (ficheiro .env em
desenvolvimento). Nunca colocar segredos neste ficheiro.
"""

from datetime import timedelta
from pathlib import Path

import django.conf.locale
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="dev-insecure-change-me")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "drf_spectacular",
]
LOCAL_APPS = [
    "apps.core",
    "apps.accounts",
    "apps.geo",
    "apps.farms",
    "apps.seasons",
    "apps.diagnosis",
    "apps.marketplace",
    "apps.prices",
    "apps.messaging",
    "apps.climate",
    "apps.sync",
    "apps.advisory",
    "apps.payments",
    "apps.subscriptions",
    "apps.dashboards",
    "apps.finance",
    "apps.logistics",
    "apps.ussd",
]
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.interfaces.web.context_processors.navigation",
            ],
        },
    },
]

# Base de dados: SQLite por omissão (corre em qualquer máquina, incluindo
# Windows sem Docker). Em staging/produção usar DATABASE_URL para PostgreSQL.
DATABASES = {
    "default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "web:login"
LOGIN_REDIRECT_URL = "web:dashboard"
LOGOUT_REDIRECT_URL = "web:home"
# F1.8: cookies de sessão inacessíveis ao JavaScript e com SameSite=Lax (Secure em produção).
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# Uploads: o resto do pedido nunca passa de 10 MB em memória (fotografias ≤ 8 MB, AG-05 §5).
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-pt"
# F3.7 (PRD-08.8): português como origem; línguas nacionais preparadas, sem tradução automática (AG-04 §2).
LANGUAGES = [
    ("pt-pt", "Português"),
    ("umb", "Umbundu"),
    ("kmb", "Kimbundu"),
    ("kg", "Kikongo"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
_EXTRA_LANG_INFO = {
    "umb": {"bidi": False, "code": "umb", "name": "Umbundu", "name_local": "Umbundu"},
    "kmb": {"bidi": False, "code": "kmb", "name": "Kimbundu", "name_local": "Kimbundu"},
    "kg": {"bidi": False, "code": "kg", "name": "Kikongo", "name_local": "Kikongo"},
}
django.conf.locale.LANG_INFO.update(_EXTRA_LANG_INFO)
TIME_ZONE = "Africa/Luanda"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Ficheiros privados (exportações de dados, PRD-01.7): nunca servidos diretamente.
PRIVATE_STORAGE_ROOT = env("PRIVATE_STORAGE_ROOT", default=str(BASE_DIR / "private"))

# Limite de upload de imagens de diagnóstico (bytes).
DIAGNOSIS_MAX_IMAGE_BYTES = 8 * 1024 * 1024
# Abaixo deste nível de confiança o diagnóstico vai para revisão humana.
DIAGNOSIS_REVIEW_THRESHOLD = env.float("DIAGNOSIS_REVIEW_THRESHOLD", default=0.70)
# Classe que implementa o classificador (ver apps/diagnosis/classifiers.py).
DIAGNOSIS_CLASSIFIER = env(
    "DIAGNOSIS_CLASSIFIER", default="apps.diagnosis.infrastructure.classifiers.HeuristicStubClassifier"
)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.interfaces.api.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    # AG-05 §5 e CLAUDE.md §12: limites globais e por âmbito (login/registo, OTP, assistente, webhooks).
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "600/min",
        "auth": "10/min",
        "otp": "5/min",
        "assistant": "30/hour",
        "webhook": "120/min",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
}

SPECTACULAR_SETTINGS = {
    # Nomes estáveis para enums com o mesmo nome de campo em módulos diferentes.
    "ENUM_NAME_OVERRIDES": {
        "PestKindEnum": "apps.diagnosis.domain.enums.PestKind.choices",
        "ListingKindEnum": "apps.marketplace.domain.enums.ListingKind.choices",
        "ActivityKindEnum": "apps.seasons.domain.enums.ActivityKind.choices",
        "DataSourceEnum": "apps.core.domain.enums.DataSource.choices",
        "PriceSourceEnum": "apps.prices.domain.enums.PriceSource.choices",
        "LoanStatusEnum": "apps.finance.domain.enums.LoanStatus.choices",
        "PolicyStatusEnum": "apps.finance.domain.enums.PolicyStatus.choices",
        "ClaimStatusEnum": "apps.finance.domain.enums.ClaimStatus.choices",
        "FreightStatusEnum": "apps.logistics.domain.enums.FreightStatus.choices",
        "FreightProposalStatusEnum": "apps.logistics.domain.enums.ProposalStatus.choices",
        "InputRequestStatusEnum": "apps.marketplace.domain.enums.InputRequestStatus.choices",
    },
    "TITLE": "AgroIntel API",
    "DESCRIPTION": "API da plataforma AgroIntel — o sistema operativo do produtor angolano.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

DIAGNOSIS_SERVICE_URL = env("DIAGNOSIS_SERVICE_URL", default="")
# Token partilhado com o serviço de IA (PRD-04.7, ADR-014).
AI_SERVICE_TOKEN = env("AI_SERVICE_TOKEN", default="")

# Mensagens (F1.1). O WhatsApp Cloud só é usado com token e ID do número; sem eles,
# usa-se NOTIFICATION_GATEWAY (Console em desenvolvimento, Fake nos testes).
NOTIFICATION_GATEWAY = env(
    "NOTIFICATION_GATEWAY", default="apps.messaging.infrastructure.gateways.ConsoleNotificationGateway"
)
WHATSAPP_TOKEN = env("WHATSAPP_TOKEN", default="")
WHATSAPP_PHONE_ID = env("WHATSAPP_PHONE_ID", default="")
WHATSAPP_API_VERSION = env("WHATSAPP_API_VERSION", default="v21.0")
# Bot (F1.9): segredo da app Meta para validar X-Hub-Signature-256 e token de verificação do webhook.
WHATSAPP_APP_SECRET = env("WHATSAPP_APP_SECRET", default="")
WHATSAPP_VERIFY_TOKEN = env("WHATSAPP_VERIFY_TOKEN", default="")
# Endereço público da web, usado em mensagens (ex.: instrução de registo).
SITE_URL = env("SITE_URL", default="http://127.0.0.1:8000")
SMS_HTTP_URL = env("SMS_HTTP_URL", default="")
SMS_HTTP_TOKEN = env("SMS_HTTP_TOKEN", default="")
SMS_SENDER = env("SMS_SENDER", default="AgroIntel")

# Assistente (F1.6, ADR-013). Sem ANTHROPIC_API_KEY usa-se o modo extrativo (Fake).
ADVISORY_RETRIEVER = env("ADVISORY_RETRIEVER", default="apps.advisory.infrastructure.retrievers.KeywordRetriever")
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY", default="")
ANTHROPIC_MODEL = env("ANTHROPIC_MODEL", default="claude-opus-5-5")

# Pagamentos (F2.2, ADR-015). "fake" simula o fornecedor; "multicaixa" só com documentação oficial.
PAYMENT_PROVIDER = env("PAYMENT_PROVIDER", default="fake")
PAYMENTS_WEBHOOK_SECRET = env("PAYMENTS_WEBHOOK_SECRET", default="")
MCX_API_URL = env("MCX_API_URL", default="")
MCX_MERCHANT_ID = env("MCX_MERCHANT_ID", default="")

# USSD (F3.6, ADR-017): token partilhado com o agregador.
USSD_TOKEN = env("USSD_TOKEN", default="")

# Celery (ADR-012). Sem Redis (Windows, testes) as tarefas correm em modo eager,
# no próprio processo. Em produção o prod.py desliga o modo eager.
CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)
CELERY_TASK_EAGER_PROPAGATES = False
CELERY_TASK_ACKS_LATE = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE: dict = {
    # AG-02 §5: alertas climáticos de 6 em 6 horas.
    "climate-weather-alerts": {"task": "climate.evaluate_weather_alerts", "schedule": 6 * 60 * 60},
    "purge-expired-exports": {"task": "sync.purge_expired_exports", "schedule": 24 * 60 * 60},
    "check-insurance-policies": {"task": "finance.check_insurance_policies", "schedule": 24 * 60 * 60},
}

# Clima (F1.2): Open-Meteo, gratuito e sem chave.
WEATHER_PROVIDER = env("WEATHER_PROVIDER", default="apps.climate.infrastructure.weather.OpenMeteoProvider")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
