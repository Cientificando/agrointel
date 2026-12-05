from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.core.domain.errors import DomainError
from apps.geo.application import services


class Command(BaseCommand):
    help = "Carrega municípios a partir de um CSV (province_code,name). Idempotente (PRD-02.4)."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=Path)

    def handle(self, *args, csv_path: Path, **options):
        if not csv_path.exists():
            raise CommandError(f"Ficheiro não encontrado: {csv_path}")
        try:
            report = services.load_municipalities(services.read_csv(csv_path))
        except DomainError as exc:
            raise CommandError(exc.message) from exc
        if report.created == 0 and report.existing == 0:
            self.stdout.write(self.style.WARNING("O ficheiro não tem municípios. Ver data/LEIA-ME.md."))
        self.stdout.write(self.style.SUCCESS(f"Municípios novos: {report.created}; já existentes: {report.existing}."))
