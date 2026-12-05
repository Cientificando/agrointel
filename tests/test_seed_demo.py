import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import User
from apps.diagnosis.models import Diagnosis
from apps.marketplace.models import Listing
from apps.prices.models import PricePoint
from apps.seasons.models import Season

pytestmark = pytest.mark.django_db


def test_seed_demo_is_idempotent_and_ready(settings, tmp_path, client, capsys):
    settings.DEBUG = True
    settings.MEDIA_ROOT = tmp_path
    call_command("seed_demo")
    counts = (
        User.objects.count(),
        Season.objects.count(),
        Listing.objects.count(),
        PricePoint.objects.count(),
        Diagnosis.objects.count(),
    )
    call_command("seed_demo")
    assert counts == (
        User.objects.count(),
        Season.objects.count(),
        Listing.objects.count(),
        PricePoint.objects.count(),
        Diagnosis.objects.count(),
    )
    assert counts == (9, 2, 3, 4, 1)
    assert {u.account_type for u in User.objects.all()} >= {
        "farmer",
        "cooperative",
        "buyer",
        "supplier",
        "agronomist",
        "agent",
        "transporter",
        "financial",
    }
    assert Diagnosis.objects.get().status == "pending_review"
    assert client.login(phone="+244923100001", password="Demo-AgroIntel-2026")
    assert "Demo-AgroIntel-2026" in capsys.readouterr().out


def test_seed_demo_refuses_without_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
