from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import AGRONOMIST, FARMER
from apps.diagnosis.application import services
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.diagnosis.domain.rules import treatments_visible
from apps.diagnosis.models import Diagnosis, Pest
from apps.farms.models import Crop
from apps.seasons.models import Season


class DiagnosisForm(forms.Form):
    image = forms.ImageField(
        label=gettext_lazy("Fotografia da planta"),
        help_text=gettext_lazy("Fotografia nítida da folha ou do fruto, até 8 MB."),
    )
    crop = forms.ModelChoiceField(label=gettext_lazy("Cultura (opcional)"), queryset=Crop.objects.all(), required=False)
    season = forms.ModelChoiceField(
        label=gettext_lazy("Campanha (opcional)"), queryset=Season.objects.none(), required=False
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["season"].queryset = Season.objects.filter(plot__farm__owner=user).select_related("crop", "plot")


class ReviewForm(forms.Form):
    pest = forms.ModelChoiceField(
        label=gettext_lazy("Praga ou doença"), queryset=Pest.objects.all(), to_field_name="code"
    )
    notes = forms.CharField(label=gettext_lazy("Notas para o produtor"), required=False, widget=forms.Textarea)


@profile_required(FARMER, "diagnostico")
def diagnosis_home(request):
    """Envio de fotografia e histórico (PRD-04.1–04.3)."""
    form = DiagnosisForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            services.submit_diagnosis(owner=request.user, source="web", **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            messages.info(request, _("Fotografia recebida. Veja o resultado no histórico."))
            return redirect("web:diagnosis")
    history = [
        {"d": d, "treatments": list(d.pest.treatments.all()) if d.pest and treatments_visible(d.status) else []}
        for d in Diagnosis.objects.filter(owner=request.user).select_related("predicted_pest", "final_pest", "crop")[
            :20
        ]
    ]
    return render(request, "diagnosis/home.html", {"form": form, "history": history})


@profile_required(AGRONOMIST, "fila")
def review_queue(request):
    """Fila do técnico (PRD-04.4): só agrónomos ou equipa."""
    queue = (
        Diagnosis.objects.filter(status=DiagnosisStatus.PENDING_REVIEW.value)
        .select_related("crop")
        .order_by("created_at")[:50]
    )
    rows = [{"d": d, "form": ReviewForm(auto_id=f"r{d.pk.hex[:8]}_%s")} for d in queue]
    return render(request, "diagnosis/queue.html", {"rows": rows})


@require_POST
@profile_required(AGRONOMIST, "fila")
def review(request, pk):
    diagnosis = get_object_or_404(Diagnosis, pk=pk)
    form = ReviewForm(request.POST)
    if form.is_valid():
        services.review(
            diagnosis, reviewer=request.user, pest=form.cleaned_data["pest"], notes=form.cleaned_data["notes"]
        )
        messages.info(request, _("Revisão guardada. O produtor foi notificado."))
    else:
        messages.error(request, _("Escolha a praga ou doença."))
    return redirect("web:review-queue")
