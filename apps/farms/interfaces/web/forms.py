from django import forms
from django.utils.translation import gettext_lazy as _

from apps.farms.domain.enums import Irrigation
from apps.farms.models import Crop
from apps.geo.models import Municipality, Province
from apps.seasons.domain.enums import ActivityKind, HarvestQuality

DATE = forms.DateInput(attrs={"type": "date"})


class FarmForm(forms.Form):
    name = forms.CharField(label=_("Nome da exploração"), max_length=120)
    province = forms.ModelChoiceField(label=_("Província"), queryset=Province.objects.all())
    municipality = forms.ModelChoiceField(label=_("Município"), queryset=Municipality.objects.all(), required=False)
    latitude = forms.DecimalField(
        label=_("Latitude"),
        max_digits=9,
        decimal_places=6,
        required=False,
        help_text=_("Necessária para receber alertas de clima. Ex.: -12.776"),
    )
    longitude = forms.DecimalField(
        label=_("Longitude"), max_digits=9, decimal_places=6, required=False, help_text=_("Ex.: 15.739")
    )


class PlotForm(forms.Form):
    name = forms.CharField(label=_("Nome da parcela"), max_length=80)
    area_ha = forms.DecimalField(label=_("Área (ha)"), max_digits=10, decimal_places=3)
    irrigation = forms.ChoiceField(label=_("Rega"), choices=Irrigation.choices())
    soil_type = forms.CharField(label=_("Tipo de solo (opcional)"), max_length=64, required=False)


class SeasonForm(forms.Form):
    crop = forms.ModelChoiceField(label=_("Cultura"), queryset=Crop.objects.all())
    variety = forms.CharField(label=_("Variedade (opcional)"), max_length=80, required=False)
    planting_date = forms.DateField(label=_("Data de sementeira"), required=False, widget=DATE)
    expected_harvest_date = forms.DateField(label=_("Colheita prevista"), required=False, widget=DATE)


class ActivityForm(forms.Form):
    kind = forms.ChoiceField(label=_("Atividade"), choices=ActivityKind.choices())
    date = forms.DateField(label=_("Data"), widget=DATE)
    description = forms.CharField(label=_("Descrição (opcional)"), max_length=255, required=False)
    cost_kz = forms.DecimalField(label=_("Custo (Kz)"), max_digits=14, decimal_places=2, initial=0)
    labor_days = forms.DecimalField(label=_("Dias de trabalho"), max_digits=8, decimal_places=2, initial=0)


class HarvestForm(forms.Form):
    date = forms.DateField(label=_("Data"), widget=DATE)
    quantity_kg = forms.DecimalField(label=_("Quantidade colhida (kg)"), max_digits=12, decimal_places=2)
    lost_kg = forms.DecimalField(label=_("Perdas (kg)"), max_digits=12, decimal_places=2, initial=0)
    quality = forms.ChoiceField(label=_("Qualidade"), choices=HarvestQuality.choices())
    close = forms.BooleanField(label=_("Fechar a campanha"), required=False)
