from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Organization
from apps.finance.application import services
from apps.finance.domain.enums import PartnerScope


class Command(BaseCommand):
    help = "Cria uma chave de API para uma instituição parceira. A chave só é mostrada uma vez (ADR-016)."

    def add_arguments(self, parser):
        parser.add_argument("organization_id")
        parser.add_argument("--nome", default="principal")
        parser.add_argument("--escopos", nargs="+", choices=PartnerScope.values(), required=True)

    def handle(self, *args, organization_id, nome, escopos, **options):
        organization = Organization.objects.filter(pk=organization_id).first()
        if organization is None:
            raise CommandError("Organização não encontrada.")
        key, raw = services.create_key(organization=organization, name=nome, scopes=escopos)
        self.stdout.write(self.style.WARNING("Guarde esta chave agora; não volta a ser mostrada:"))
        self.stdout.write(raw)
