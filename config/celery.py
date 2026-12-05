"""Aplicação Celery (ADR-012).

Em desenvolvimento e testes `CELERY_TASK_ALWAYS_EAGER=True`: as tarefas correm no
próprio processo e o Redis não é necessário. Em produção, worker e beat correm em
contentores Linux com `REDIS_URL`.
"""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("agrointel")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
