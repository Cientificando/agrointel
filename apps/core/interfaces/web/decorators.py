"""Controlo de acesso das vistas web (PRD-16.1): anónimo → entrar; perfil errado → 403."""

from collections.abc import Callable
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils.translation import gettext

from apps.core.application.flags import is_enabled

from .navigation import allowed


def profile_required(profiles: frozenset[str], section: str = "") -> Callable:
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not allowed(request.user, profiles):
                raise PermissionDenied
            request.nav_section = section
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def flag_required(key: str) -> Callable:
    """ADR-011: com a flag desligada o ecrã não existe (404)."""

    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not is_enabled(key):
                raise Http404
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def add_domain_error(form, exc) -> None:
    """PRD-16.2: a mensagem do DomainError aparece no formulário, em português."""
    form.add_error(None, gettext(exc.message))
