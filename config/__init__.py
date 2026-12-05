"""Carrega a aplicação Celery com o Django (ADR-012)."""

from .celery import app as celery_app

__all__ = ("celery_app",)
