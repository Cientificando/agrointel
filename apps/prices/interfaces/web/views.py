from django import forms
from django.shortcuts import render
from django.utils.translation import gettext_lazy

from apps.core.interfaces.web.decorators import profile_required
from apps.core.interfaces.web.navigation import EVERYONE
from apps.farms.models import Crop
from apps.geo.models import Province
from apps.prices.application import services
from apps.prices.models import PricePoint


class PriceFilterForm(forms.Form):
    crop = forms.ModelChoiceField(label=gettext_lazy("Produto"), queryset=Crop.objects.all())
    province = forms.ModelChoiceField(
        label=gettext_lazy("Província"),
        queryset=Province.objects.all(),
        required=False,
        empty_label=gettext_lazy("Todas"),
    )


@profile_required(EVERYONE, "precos")
def prices(request):
    """Preços de referência (PRD-06.2): mínimo, mediana e máximo dos últimos 30 dias, com fonte."""
    form = PriceFilterForm(request.GET or None)
    summary, recent = None, PricePoint.objects.select_related("crop", "province")[:30]
    if form.is_valid():
        crop, province = form.cleaned_data["crop"], form.cleaned_data.get("province")
        summary = services.summary(crop_id=crop.id, province_id=province.id if province else None)
        recent = PricePoint.objects.filter(crop=crop).select_related("crop", "province")
        if province:
            recent = recent.filter(province=province)
        recent = recent[:30]
    return render(request, "prices/prices.html", {"form": form, "summary": summary, "recent": recent})
