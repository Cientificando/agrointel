from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _

from apps.accounts.domain.enums import AccountType, ConsentScope, Language
from apps.accounts.domain.rules import SELF_SERVICE_TYPES, normalize_phone
from apps.accounts.models import Organization
from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.ratelimit import hit
from apps.geo.models import Province


class PhoneLoginForm(AuthenticationForm):
    username = forms.CharField(label=_("Telefone"), help_text=_("Ex.: 923 456 789"), max_length=20)

    def clean(self):
        raw = self.data.get("username", "")
        ip = self.request.META.get("REMOTE_ADDR", "") if self.request else ""
        if hit(f"login:{ip}:{raw}", limit=10, window_seconds=600):
            raise forms.ValidationError(_("Demasiadas tentativas. Aguarde 10 minutos e tente de novo."))
        try:
            self.cleaned_data["username"] = normalize_phone(raw)
        except DomainError as exc:
            raise forms.ValidationError(exc.message) from exc
        return super().clean()


class RegisterForm(forms.Form):
    full_name = forms.CharField(label=_("Nome completo"), max_length=150)
    phone = forms.CharField(label=_("Telefone"), help_text=_("Ex.: 923 456 789"), max_length=20)
    account_type = forms.ChoiceField(
        label=_("Tipo de conta"), choices=[(t.value, t.label) for t in AccountType if t in SELF_SERVICE_TYPES]
    )
    province = forms.ModelChoiceField(label=_("Província"), queryset=Province.objects.all(), required=False)
    password = forms.CharField(
        label=_("Palavra-passe"), widget=forms.PasswordInput, min_length=8, help_text=_("Pelo menos 8 caracteres.")
    )

    def clean_password(self):
        value = self.cleaned_data["password"]
        validate_password(value)
        return value


class OtpForm(forms.Form):
    code = forms.RegexField(
        label=_("Código recebido por SMS"),
        regex=r"^\d{6}$",
        max_length=6,
        error_messages={"invalid": _("O código tem 6 dígitos.")},
    )


class ProfileForm(forms.Form):
    full_name = forms.CharField(label=_("Nome completo"), max_length=150)
    email = forms.EmailField(label=_("Email (opcional)"), required=False)
    province = forms.ModelChoiceField(label=_("Província"), queryset=Province.objects.all(), required=False)
    preferred_language = forms.ChoiceField(label=_("Língua"), choices=Language.choices())


class ConsentForm(forms.Form):
    scope = forms.ChoiceField(label=_("Para quê"), choices=ConsentScope.choices())
    granted_to = forms.ModelChoiceField(label=_("Parceiro"), queryset=Organization.objects.all())
