import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from django.conf import settings

ROOT = Path(settings.BASE_DIR)


def run(cmd: list[str], **env: str) -> subprocess.CompletedProcess:
    full_env = {**os.environ, "PYTHONIOENCODING": "utf-8", **env}
    full_env.pop("DJANGO_SETTINGS_MODULE", None)
    full_env.update({k: v for k, v in env.items()})
    return subprocess.run(cmd, cwd=ROOT, env=full_env, capture_output=True, text=True, encoding="utf-8", timeout=180)


def test_check_deploy_without_warnings_prd_08_9():
    result = run(
        [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
        DJANGO_SETTINGS_MODULE="config.settings.prod",
        SECRET_KEY=secrets.token_urlsafe(64),
        ALLOWED_HOSTS="agrointel.example",
        SENTRY_DSN="",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "System check identified no issues" in result.stdout


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker não está instalado nesta máquina.")
def test_production_compose_validates_prd_08_10():
    env = {"POSTGRES_PASSWORD": "teste", "DOMAIN": "agrointel.example"}
    result = run(["docker", "compose", "-f", "docker-compose.prod.yml", "config", "--services"], **env)
    assert result.returncode == 0, result.stderr
    assert set(result.stdout.split()) == {"web", "worker", "beat", "redis", "db", "ai", "caddy"}
    missing = run(
        ["docker", "compose", "-f", "docker-compose.prod.yml", "config", "--quiet"], DOMAIN="x", POSTGRES_PASSWORD=""
    )
    assert missing.returncode != 0  # sem palavra-passe da base de dados não arranca


def test_backup_script_keeps_30_days():
    script = (ROOT / "scripts" / "backup.sh").read_text(encoding="utf-8")
    assert "pg_dump" in script and 'RETENTION_DAYS="${RETENTION_DAYS:-30}"' in script and "-mtime" in script
    assert "\r\n" not in script
    bash = shutil.which("bash")
    if bash:
        assert subprocess.run([bash, "-n", "scripts/backup.sh"], cwd=ROOT).returncode == 0


def test_caddy_never_serves_private_media():
    caddyfile = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    assert "handle /media/listings/*" in caddyfile
    assert 'handle /media/* {\n\t\trespond "Não encontrado" 404' in caddyfile


def test_json_logging_formatter_available():
    from pythonjsonlogger.json import JsonFormatter

    assert JsonFormatter is not None
