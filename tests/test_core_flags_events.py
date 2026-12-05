from dataclasses import dataclass

import pytest
from django.db import transaction
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from apps.core.application import events
from apps.core.application.flags import is_enabled
from apps.core.domain import flags as flag_keys
from apps.core.domain.events import DomainEvent
from apps.core.interfaces.api.permissions import flag_required
from apps.core.models import FeatureFlag

pytestmark = pytest.mark.django_db


@dataclass(frozen=True)
class SomethingHappened(DomainEvent):
    thing_id: str


class PaymentsProbe(APIView):
    permission_classes = [flag_required("payments")]

    def get(self, request):
        return Response({"ok": True})


def test_f2_f3_flags_seeded_off_adr_011():
    seeded = dict(FeatureFlag.objects.values_list("key", "is_active"))
    for key in flag_keys.DESCRIPTIONS:
        assert seeded[key] is False


def test_flag_off_hides_endpoint_prd_08_6(flags):
    view = PaymentsProbe.as_view()
    request = APIRequestFactory().get("/probe/")
    assert view(request).status_code == 404
    flags("payments")
    assert view(APIRequestFactory().get("/probe/")).status_code == 200


def test_unknown_flag_is_off():
    assert is_enabled("nao-existe") is False


def test_events_fire_only_after_commit_prd_08_7(oncommit):
    received: list[str] = []

    def handler(event):
        received.append(event.thing_id)

    events.subscribe(SomethingHappened, handler)
    events.subscribe(SomethingHappened, handler)  # idempotente
    try:
        with oncommit():
            events.publish(SomethingHappened("a"))
            assert received == []  # ainda dentro da transação
        assert received == ["a"]
    finally:
        events.unsubscribe(SomethingHappened, handler)


def test_events_do_not_fire_on_rollback_prd_08_7(oncommit):
    received: list[str] = []
    events.subscribe(SomethingHappened, received.append)
    try:
        with oncommit():
            try:
                with transaction.atomic():
                    events.publish(SomethingHappened("b"))
                    raise RuntimeError("falha a meio")
            except RuntimeError:
                pass
        assert received == []
    finally:
        events.unsubscribe(SomethingHappened, received.append)


def test_failing_subscriber_does_not_block_others(oncommit):
    received: list[str] = []

    def broken(event):
        raise ValueError("avaria")

    events.subscribe(SomethingHappened, broken)
    events.subscribe(SomethingHappened, received.append)
    try:
        with oncommit():
            events.publish(SomethingHappened("c"))
        assert len(received) == 1
    finally:
        events.unsubscribe(SomethingHappened, broken)
        events.unsubscribe(SomethingHappened, received.append)


def test_celery_runs_eager_without_redis_adr_012(settings):
    from config.celery import app

    assert settings.CELERY_TASK_ALWAYS_EAGER is True

    @app.task
    def add(a, b):
        return a + b

    assert add.delay(2, 3).get() == 5
