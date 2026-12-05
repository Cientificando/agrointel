"""Feature flags (ADR-011)."""

from apps.core.infrastructure.django.models import FeatureFlag


def is_enabled(key: str) -> bool:
    """Uma flag inexistente conta como desligada."""
    return FeatureFlag.objects.filter(key=key, is_active=True).exists()
