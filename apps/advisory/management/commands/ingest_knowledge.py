from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.advisory.application import services
from apps.core.domain.errors import DomainError

SUPPORTED = {".md", ".txt", ".pdf"}


def read_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        return "\n\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8")


class Command(BaseCommand):
    help = (
        "Importa fichas técnicas (.md, .txt, .pdf) para a base de conhecimento. Sem --validado-por ficam em "
        "rascunho e só são usadas depois de validadas no painel (PRD-13.2). Idempotente."
    )

    def add_arguments(self, parser):
        parser.add_argument("folder", type=Path)
        parser.add_argument("--fonte", required=True, help="Instituição/publicação de origem (ex.: IDA, FAO).")
        parser.add_argument("--validado-por", default="", help="Nome do técnico agrónomo que validou o conteúdo.")

    def handle(self, *args, folder: Path, fonte: str, validado_por: str, **options):
        if not folder.is_dir():
            raise CommandError(f"Pasta não encontrada: {folder}")
        created = skipped = 0
        for path in sorted(p for p in folder.rglob("*") if p.suffix.lower() in SUPPORTED):
            try:
                _, new = services.ingest_document(
                    title=path.stem.replace("-", " ").replace("_", " ").strip().capitalize(),
                    text=read_text(path),
                    source=fonte,
                    filename=path.name,
                    validated_by=validado_por,
                )
            except DomainError as exc:
                self.stderr.write(self.style.WARNING(exc.message))
                continue
            created += new
            skipped += not new
        state = "validados" if validado_por else "em rascunho (validar no painel)"
        self.stdout.write(self.style.SUCCESS(f"Documentos novos: {created} ({state}); já existentes: {skipped}."))
