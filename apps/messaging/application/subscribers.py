"""Subscritores de eventos de domínio que geram notificações (AG-01 §4, PRD-14.1)."""

from django.contrib.auth import get_user_model

from apps.climate.domain.events import AlertRaised
from apps.core.application.events import subscribe
from apps.diagnosis.domain.events import DiagnosisConfirmed, DiagnosisCorrected, DiagnosisReviewed
from apps.marketplace.domain.events import OfferAccepted

from . import services


def _user(user_id: str):
    return get_user_model().objects.filter(pk=user_id, is_active=True).first()


def on_diagnosis_reviewed(event: DiagnosisReviewed) -> None:
    """Fecha a PRD-04.5: o produtor é notificado da revisão do técnico."""
    user = _user(event.owner_id)
    if user is not None:
        services.notify(
            recipient=user,
            template="diagnosis_reviewed",
            context={"diagnosis_id": event.diagnosis_id, "pest_name": event.pest_name},
        )


def on_offer_accepted(event: OfferAccepted) -> None:
    user = _user(event.offer_author_id)
    if user is not None:
        services.notify(
            recipient=user,
            template="offer_accepted",
            context={"order_id": event.order_id, "listing_title": event.listing_title},
        )


def on_alert_raised(event: AlertRaised) -> None:
    """PRD-05.3: o alerta segue pelos canais do produtor (WhatsApp por omissão)."""
    for user in get_user_model().objects.filter(pk__in=event.recipient_ids, is_active=True):
        services.notify(
            recipient=user, template="weather_alert", context={"alert_id": event.alert_id, "message": event.message}
        )


def register() -> None:
    subscribe(AlertRaised, on_alert_raised)
    subscribe(DiagnosisConfirmed, on_diagnosis_reviewed)
    subscribe(DiagnosisCorrected, on_diagnosis_reviewed)
    subscribe(OfferAccepted, on_offer_accepted)
