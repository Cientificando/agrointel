"""Dados de demonstração (CLAUDE.md §9). Só com DEBUG=True. Idempotente.

Cria um utilizador por perfil (palavra-passe Demo-AgroIntel-2026), uma cooperativa, explorações, campanhas,
anúncios, preços e um diagnóstico pendente. Nada aqui é conteúdo agronómico: não há tratamentos nem doses.
"""

import io
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image

from apps.accounts.models import Membership, Organization, User
from apps.diagnosis.models import Diagnosis
from apps.farms.models import Crop, Farm, Plot
from apps.geo.models import Province
from apps.marketplace.models import Listing
from apps.prices.models import PricePoint
from apps.seasons.models import Activity, Harvest, Season

PASSWORD = "Demo-AgroIntel-2026"
NOTE = "Dados de demonstração"
USERS = [
    ("+244923100000", "Equipa AgroIntel (demo)", "agronomist", {"is_staff": True, "is_superuser": True}),
    ("+244923100001", "Maria Kiala (demo)", "farmer", {}),
    ("+244923100002", "Cooperativa Esperança (demo)", "cooperative", {}),
    ("+244923100003", "Compradora Planalto (demo)", "buyer", {}),
    ("+244923100004", "Insumos do Centro (demo)", "supplier", {}),
    ("+244923100005", "Eng.ª Técnica (demo)", "agronomist", {}),
    ("+244923100006", "Agente de Campo (demo)", "agent", {}),
    ("+244923100007", "Transportes Kwanza (demo)", "transporter", {}),
    ("+244923100008", "Banco Parceiro (demo)", "financial", {}),
]


def _jpeg() -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (46, 157, 91)).save(buf, format="JPEG")
    return SimpleUploadedFile("demo.jpg", buf.getvalue(), content_type="image/jpeg")


class Command(BaseCommand):
    help = "Cria dados de demonstração (só com DEBUG=True). Pode correr-se várias vezes."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("O seed_demo só corre com DEBUG=True (nunca em produção).")
        huambo = Province.objects.get(code="huambo")
        users: dict[str, User] = {}
        for phone, name, kind, extra in USERS:
            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={
                    "full_name": name,
                    "account_type": kind,
                    "province": huambo,
                    "phone_verified_at": timezone.now(),
                    **extra,
                },
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            users[kind if kind not in users else f"{kind}_2"] = user
        farmer, coop_user = users["farmer"], users["cooperative"]

        coop, _ = Organization.objects.get_or_create(
            name="Cooperativa Esperança (demo)", defaults={"kind": "cooperative", "province": huambo}
        )
        Membership.objects.get_or_create(user=coop_user, organization=coop, defaults={"role": "admin"})
        Membership.objects.get_or_create(user=farmer, organization=coop, defaults={"role": "member"})
        Organization.objects.get_or_create(name="Banco Parceiro (demo)", defaults={"kind": "financial"})

        maize, tomato, beans = (Crop.objects.get(code=c) for c in ("milho", "tomate", "feijao"))
        farm, _ = Farm.objects.get_or_create(
            owner=farmer,
            name="Lavra do Bailundo (demo)",
            defaults={
                "province": huambo,
                "latitude": Decimal("-12.776000"),
                "longitude": Decimal("15.739000"),
                "source": "web",
                "created_by": farmer,
            },
        )
        plot_a, _ = Plot.objects.get_or_create(farm=farm, name="Parcela A", defaults={"area_ha": Decimal("2.000")})
        plot_b, _ = Plot.objects.get_or_create(farm=farm, name="Parcela B", defaults={"area_ha": Decimal("0.500")})
        today = timezone.localdate()
        active, created = Season.objects.get_or_create(
            plot=plot_a,
            crop=maize,
            status="active",
            defaults={
                "planting_date": today - timedelta(days=40),
                "expected_harvest_date": today + timedelta(days=80),
                "created_by": farmer,
            },
        )
        if created:
            Activity.objects.create(
                season=active,
                kind="land_prep",
                date=today - timedelta(days=45),
                cost_kz=Decimal("30000"),
                labor_days=Decimal("3"),
            )
            Activity.objects.create(
                season=active,
                kind="planting",
                date=today - timedelta(days=40),
                cost_kz=Decimal("45000"),
                labor_days=Decimal("2"),
            )
        closed, created = Season.objects.get_or_create(
            plot=plot_b,
            crop=tomato,
            status="harvested",
            defaults={
                "planting_date": today - timedelta(days=150),
                "closed_at": today - timedelta(days=20),
                "created_by": farmer,
            },
        )
        if created:
            Harvest.objects.create(
                season=closed, date=today - timedelta(days=20), quantity_kg=Decimal("4000"), lost_kg=Decimal("300")
            )

        listings = [
            (farmer, "product", "Milho seco, 2 t (demo)", maize, Decimal("2000"), "kg", Decimal("250")),
            (users["buyer"], "demand", "Procuramos feijão (demo)", beans, Decimal("5000"), "kg", None),
            (
                users["supplier"],
                "input",
                "Sementes de milho, sacos de 25 kg (demo)",
                maize,
                Decimal("40"),
                "un",
                Decimal("18000"),
            ),
        ]
        for owner, kind, title, crop, qty, unit, price in listings:
            Listing.objects.get_or_create(
                owner=owner,
                title=title,
                defaults={
                    "kind": kind,
                    "crop": crop,
                    "quantity": qty,
                    "unit": unit,
                    "price_kz": price,
                    "province": huambo,
                    "description": NOTE,
                    "created_by": owner,
                },
            )

        if not PricePoint.objects.filter(source_note=NOTE).exists():
            for days, value in ((1, "240"), (3, "255"), (6, "250"), (10, "235")):
                PricePoint.objects.create(
                    crop=maize,
                    province=huambo,
                    market="Mercado do Huambo (demo)",
                    price_kz=Decimal(value),
                    observed_on=today - timedelta(days=days),
                    source="agent",
                    source_note=NOTE,
                    recorded_by=users["agent"],
                )

        if not Diagnosis.objects.filter(owner=farmer, status="pending_review").exists():
            Diagnosis.objects.create(
                owner=farmer, created_by=farmer, image=_jpeg(), crop=maize, season=active, source="web"
            )

        self.stdout.write(
            self.style.SUCCESS(f"Dados de demonstração prontos. Palavra-passe de todas as contas: {PASSWORD}")
        )
        for phone, name, kind, _ in USERS:
            self.stdout.write(f"  {phone}  {kind:<12} {name}")
