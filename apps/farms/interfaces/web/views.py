from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import FARMER
from apps.farms.application import services
from apps.farms.models import Farm

from .forms import FarmForm, PlotForm, SeasonForm


@profile_required(FARMER, "campo")
def farm_list(request):
    form = FarmForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            farm = services.create_farm(owner=request.user, source="web", **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            messages.info(request, _("Exploração criada."))
            return redirect("web:farm-detail", farm.pk)
    farms = Farm.objects.filter(owner=request.user).prefetch_related("plots")
    return render(request, "farms/farm_list.html", {"farms": farms, "form": form})


@profile_required(FARMER, "campo")
def farm_detail(request, pk):
    farm = get_object_or_404(Farm, pk=pk, owner=request.user)
    form = PlotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.save_plot(farm=farm, user=request.user, **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            messages.info(request, _("Parcela criada."))
            return redirect("web:farm-detail", farm.pk)
    plots = farm.plots.prefetch_related("seasons__crop")
    return render(
        request, "farms/farm_detail.html", {"farm": farm, "plots": plots, "form": form, "season_form": SeasonForm()}
    )
