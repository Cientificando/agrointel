from django.shortcuts import redirect, render
from django.utils import timezone

from apps.climate.models import Alert
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.diagnosis.models import Diagnosis
from apps.farms.models import Farm
from apps.marketplace.domain.enums import OfferStatus
from apps.marketplace.models import Offer
from apps.seasons.domain.enums import SeasonStatus
from apps.seasons.models import Season

from .decorators import profile_required
from .navigation import AGRONOMIST, EVERYONE, FARMER


def landing(request):
    if request.user.is_authenticated:
        return redirect("web:dashboard")
    return render(request, "home.html")


@profile_required(EVERYONE, "inicio")
def dashboard(request):
    """Início: alertas e tarefas do dia (AG-06 §3)."""
    user = request.user
    context: dict = {
        "alerts": Alert.objects.filter(recipients=user, valid_until__gte=timezone.now()).order_by("-created_at")[:5],
        "pending_offers": Offer.objects.filter(listing__owner=user, status=OfferStatus.PENDING.value).count(),
    }
    context["is_farmer"] = user.account_type in FARMER
    context["is_agronomist"] = user.account_type in AGRONOMIST or user.is_staff
    if context["is_farmer"]:
        context["seasons"] = (
            Season.objects.filter(plot__farm__owner=user, status=SeasonStatus.ACTIVE.value)
            .select_related("crop", "plot__farm")
            .order_by("expected_harvest_date")[:6]
        )
        context["farms_without_location"] = Farm.objects.filter(owner=user, latitude__isnull=True).count()
    if context["is_agronomist"]:
        context["queue_size"] = Diagnosis.objects.filter(status=DiagnosisStatus.PENDING_REVIEW.value).count()
    return render(request, "core/dashboard.html", context)
