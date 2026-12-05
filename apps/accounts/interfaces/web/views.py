from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.application import services
from apps.accounts.models import Consent
from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import EVERYONE
from apps.core.interfaces.web.ratelimit import hit
from apps.sync.application import exports
from apps.sync.models import DataExport

from .forms import ConsentForm, OtpForm, PhoneLoginForm, ProfileForm, RegisterForm


class PhoneLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = PhoneLoginForm
    redirect_authenticated_user = True


def register(request):
    if request.user.is_authenticated:
        return redirect("web:dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if hit(f"register:{request.META.get('REMOTE_ADDR', '')}", limit=10, window_seconds=600):
            form.add_error(None, _("Demasiados registos a partir desta ligação. Tente mais tarde."))
        else:
            data = form.cleaned_data
            try:
                user = services.register_user(
                    phone=data["phone"],
                    password=data["password"],
                    full_name=data["full_name"],
                    account_type=data["account_type"],
                    province=data["province"],
                )
            except DomainError as exc:
                add_domain_error(form, exc)
            else:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                return redirect("web:otp")
    return render(request, "accounts/register.html", {"form": form})


@profile_required(EVERYONE, "conta")
def otp(request):
    """PRD-01.4: pedir e confirmar o código por SMS."""
    form = OtpForm(request.POST if request.POST.get("action") == "verify" else None)
    if request.method == "POST":
        try:
            if request.POST.get("action") == "request":
                services.request_otp(request.user)
                messages.info(request, _("Enviámos um código por SMS. É válido durante 10 minutos."))
                return redirect("web:otp")
            if form.is_valid():
                services.verify_otp(request.user, form.cleaned_data["code"])
                messages.info(request, _("Telefone confirmado."))
                return redirect("web:dashboard")
        except DomainError as exc:
            add_domain_error(form, exc)
    return render(request, "accounts/otp.html", {"form": form})


@profile_required(EVERYONE, "conta")
def account(request):
    """Conta: perfil, consentimentos (ADR-005) e exportação de dados (PRD-01.7)."""
    user = request.user
    initial = {
        "full_name": user.full_name,
        "email": user.email,
        "province": user.province,
        "preferred_language": user.preferred_language,
    }
    profile_form = ProfileForm(request.POST if request.POST.get("action") == "profile" else None, initial=initial)
    consent_form = ConsentForm(request.POST if request.POST.get("action") == "consent" else None)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "profile" and profile_form.is_valid():
            for key, value in profile_form.cleaned_data.items():
                setattr(user, key, value)
            user.save(update_fields=list(profile_form.cleaned_data))
            messages.info(request, _("Perfil atualizado."))
            return redirect("web:account")
        if action == "consent" and consent_form.is_valid():
            Consent.objects.create(user=user, **consent_form.cleaned_data)
            messages.info(request, _("Consentimento registado. Pode revogá-lo a qualquer momento."))
            return redirect("web:account")
        if action == "export":
            exports.request_export(user)
            messages.info(request, _("A exportação está a ser preparada. O link fica válido durante 24 horas."))
            return redirect("web:account")
    context = {
        "profile_form": profile_form,
        "consent_form": consent_form,
        "consents": Consent.objects.filter(user=user).select_related("granted_to"),
        "exports": [
            {"export": e, "token": exports.signed_token(e) if e.status == "ready" and e.file else None}
            for e in DataExport.objects.filter(user=user)[:5]
        ],
    }
    return render(request, "accounts/account.html", context)


@require_POST
@profile_required(EVERYONE, "conta")
def revoke_consent(request, pk):
    services.revoke_consent(get_object_or_404(Consent, pk=pk, user=request.user))
    messages.info(request, _("Consentimento revogado."))
    return redirect("web:account")
