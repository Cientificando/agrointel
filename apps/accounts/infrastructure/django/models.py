import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from apps.accounts.domain.enums import AccountType, ConsentScope, Language, MembershipRole
from apps.accounts.domain.rules import FARMER_TYPES
from apps.core.infrastructure.django.models import TimeStampedModel


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, phone, password, **extra):
        if not phone:
            raise ValueError("O telefone é obrigatório.")
        user = self.model(phone=phone, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, phone, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(phone, password, **extra)

    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("account_type", AccountType.AGRONOMIST.value)
        return self._create_user(phone, password, **extra)


class User(AbstractUser):
    """Utilizador autenticado por telefone (ADR-009)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None  # type: ignore[assignment]
    phone = models.CharField("telefone", max_length=13, unique=True)
    email = models.EmailField("email", blank=True)
    full_name = models.CharField("nome completo", max_length=150)
    account_type = models.CharField(
        "tipo de conta", max_length=16, choices=AccountType.choices(), default=AccountType.FARMER.value
    )
    province = models.ForeignKey(
        "geo.Province", verbose_name="província", on_delete=models.SET_NULL, null=True, blank=True
    )
    preferred_language = models.CharField(
        "língua preferida", max_length=8, choices=Language.choices(), default=Language.PT.value
    )
    phone_verified_at = models.DateTimeField("telefone verificado em", null=True, blank=True)

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()  # type: ignore[assignment,misc]

    class Meta:
        verbose_name = "utilizador"
        verbose_name_plural = "utilizadores"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(account_type__in=AccountType.values()), name="user_account_type_valid"
            )
        ]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone})"

    @property
    def is_farmer(self) -> bool:
        return self.account_type in FARMER_TYPES

    @property
    def phone_verified(self) -> bool:
        return self.phone_verified_at is not None


class PhoneOTP(TimeStampedModel):
    """Código de verificação por SMS (PRD-01.4). Só se guarda o HMAC do código."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="otps")
    code_hash = models.CharField("HMAC do código", max_length=64)
    expires_at = models.DateTimeField("expira em")
    attempts = models.PositiveSmallIntegerField("tentativas", default=0)
    consumed_at = models.DateTimeField("usado em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "código OTP"
        verbose_name_plural = "códigos OTP"
        constraints = [models.CheckConstraint(condition=models.Q(attempts__lte=5), name="otp_attempts_max_5")]


class Organization(TimeStampedModel):
    name = models.CharField("nome", max_length=200)
    nif = models.CharField("NIF", max_length=20, blank=True)
    kind = models.CharField("tipo", max_length=16, choices=AccountType.choices())
    province = models.ForeignKey(
        "geo.Province", verbose_name="província", on_delete=models.SET_NULL, null=True, blank=True
    )
    members = models.ManyToManyField(User, through="Membership", related_name="organizations")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "organização"
        verbose_name_plural = "organizações"

    def __str__(self) -> str:
        return self.name


class Membership(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    role = models.CharField(
        "papel", max_length=8, choices=MembershipRole.choices(), default=MembershipRole.MEMBER.value
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "membro"
        constraints = [
            models.UniqueConstraint(fields=["user", "organization"], name="unique_membership"),
            models.CheckConstraint(condition=models.Q(role__in=MembershipRole.values()), name="membership_role_valid"),
        ]


class Consent(TimeStampedModel):
    """Consentimento explícito e revogável (ADR-005, PRD-01.6)."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="consents")
    scope = models.CharField("âmbito", max_length=16, choices=ConsentScope.choices())
    granted_to = models.ForeignKey(
        Organization, on_delete=models.CASCADE, null=True, blank=True, related_name="received_consents"
    )
    revoked_at = models.DateTimeField("revogado em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "consentimento"
        constraints = [
            models.CheckConstraint(condition=models.Q(scope__in=ConsentScope.values()), name="consent_scope_valid")
        ]

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None

    @property
    def owner_id(self):
        return self.user_id
