from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import FARMER
from apps.farms.interfaces.web.forms import ActivityForm, HarvestForm, SeasonForm
from apps.farms.models import Plot
from apps.seasons.application import services
from apps.seasons.models import Season


def _season(request, pk) -> Season:
    return get_object_or_404(Season.objects.select_related("plot__farm", "crop"), pk=pk, plot__farm__owner=request.user)


@require_POST
@profile_required(FARMER, "campo")
def season_create(request, plot_pk):
    plot = get_object_or_404(Plot.objects.select_related("farm"), pk=plot_pk, farm__owner=request.user)
    form = SeasonForm(request.POST)
    if form.is_valid():
        try:
            season = services.create_season(user=request.user, plot=plot, source="web", **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            return redirect("web:season-detail", season.pk)
    return render(request, "farms/season_form.html", {"form": form, "plot": plot}, status=400)


@profile_required(FARMER, "campo")
def season_detail(request, pk):
    season = _season(request, pk)
    activity_form, harvest_form = ActivityForm(), HarvestForm()
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "activity":
                activity_form = ActivityForm(request.POST)
                if activity_form.is_valid():
                    services.add_activity(season=season, **activity_form.cleaned_data)
                    season.refresh_from_db()
                    activity_form = ActivityForm()
                if request.headers.get("HX-Request"):
                    return render(request, "farms/_activities.html", {"season": season, "activity_form": activity_form})
            elif action == "harvest":
                harvest_form = HarvestForm(request.POST)
                if harvest_form.is_valid():
                    data = dict(harvest_form.cleaned_data)
                    services.record_harvest(season, close=data.pop("close"), **data)
                    messages.info(request, _("Colheita registada."))
                    return redirect("web:season-detail", season.pk)
            elif action == "lost":
                services.mark_lost(season, reason=request.POST.get("reason", ""))
                messages.info(request, _("Campanha marcada como perdida."))
                return redirect("web:season-detail", season.pk)
        except DomainError as exc:
            if action == "activity":
                add_domain_error(activity_form, exc)
                if request.headers.get("HX-Request"):
                    return render(request, "farms/_activities.html", {"season": season, "activity_form": activity_form})
            elif action == "harvest":
                add_domain_error(harvest_form, exc)
            else:
                messages.error(request, exc.message)
    context = {
        "season": season,
        "metrics": services.season_metrics(season),
        "activity_form": activity_form,
        "harvest_form": harvest_form,
    }
    return render(request, "farms/season_detail.html", context)
