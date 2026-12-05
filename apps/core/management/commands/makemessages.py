"""`makemessages` do projeto (F3.7, PRD-08.8).

Extrai também as mensagens de `DomainError(...)` e `RateLimited(...)`, que vivem no domínio (sem Django)
e são traduzidas na fronteira com `gettext`. Ignora pastas que não são da interface Django.
"""

from django.core.management.commands import makemessages

IGNORED = [".venv", "venv", "mobile", "services", "training", "node_modules", "staticfiles", "htmlcov"]


class Command(makemessages.Command):
    xgettext_options = [*makemessages.Command.xgettext_options, "--keyword=DomainError", "--keyword=RateLimited"]

    def handle(self, *args, **options):
        options["ignore_patterns"] = [*options.get("ignore_patterns", []), *IGNORED]
        options.setdefault("no_obsolete", True)
        return super().handle(*args, **options)
