from .base import *  # noqa: F401,F403
from .base import env

# SQLite em memória por omissão; o CI define TEST_DATABASE_URL para PostgreSQL (ADR-010).
DATABASES = {"default": env.db("TEST_DATABASE_URL", default="sqlite://:memory:")}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
REST_FRAMEWORK = {  # noqa: F405
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_CLASSES": [],
    # Limites altos nos testes; os limites de negócio (OTP, assistente) são testados no domínio.
    "DEFAULT_THROTTLE_RATES": {k: "10000/min" for k in ("anon", "user", "auth", "otp", "assistant", "webhook")},
}
MEDIA_ROOT = BASE_DIR / ".test-media"  # noqa: F405
SECRET_KEY = "test-only-secret-key-with-enough-length-for-hs256-0123456789"
NOTIFICATION_GATEWAY = "apps.messaging.infrastructure.gateways.FakeNotificationGateway"
WHATSAPP_TOKEN = ""
WHATSAPP_PHONE_ID = ""
SMS_HTTP_URL = ""
WEATHER_PROVIDER = "apps.climate.infrastructure.weather.FakeWeatherProvider"
PRIVATE_STORAGE_ROOT = str(BASE_DIR / ".test-private")  # noqa: F405
ANTHROPIC_API_KEY = ""
PAYMENT_PROVIDER = "fake"
PAYMENTS_WEBHOOK_SECRET = "segredo-de-teste-pagamentos"
USSD_TOKEN = "token-ussd-teste"
