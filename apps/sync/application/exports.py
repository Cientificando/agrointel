"""Exportação dos próprios dados (PRD-01.7): zip com data.json e um CSV por entidade."""

import csv
import io
import json
import logging
import zipfile
from datetime import timedelta
from functools import partial

from django.core import signing
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from apps.core.domain.errors import DomainError
from apps.sync.application.services import EntityHandler
from apps.sync.domain.enums import ExportStatus
from apps.sync.infrastructure.django.models import DataExport

logger = logging.getLogger(__name__)

LINK_VALIDITY = timedelta(hours=24)
SIGNING_SALT = "agrointel.data-export"


def request_export(user) -> DataExport:
    export = DataExport.objects.create(user=user)
    transaction.on_commit(partial(_schedule, str(export.pk)))
    return export


def _schedule(export_id: str) -> None:
    from apps.sync.tasks import build_data_export

    build_data_export.delay(export_id)


def _profile(user) -> dict:
    return {
        "phone": user.phone,
        "full_name": user.full_name,
        "email": user.email,
        "account_type": user.account_type,
        "province": user.province_id,
        "preferred_language": user.preferred_language,
        "date_joined": user.date_joined.isoformat(),
        "consents": [
            {
                "scope": c.scope,
                "granted_to": str(c.granted_to_id) if c.granted_to_id else None,
                "created_at": c.created_at.isoformat(),
                "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None,
            }
            for c in user.consents.all()
        ],
    }


def build(export_id: str, handlers: dict[str, EntityHandler]) -> DataExport:
    """Idempotente: uma exportação pronta não é refeita."""
    export = DataExport.objects.select_related("user").get(pk=export_id)
    if export.status == ExportStatus.READY:
        return export
    try:
        user = export.user
        data: dict = {"generated_at": timezone.now().isoformat(), "profile": _profile(user)}
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, handler in handlers.items():
                rows = [handler.dump(obj) for obj in handler.model.objects.filter(**{handler.owner_lookup: user})]
                data[name] = rows
                archive.writestr(f"{name}.csv", _csv(rows))
            archive.writestr("data.json", json.dumps(data, ensure_ascii=False, indent=2, default=str))
        export.file.save(f"{export.pk}.zip", ContentFile(buffer.getvalue()), save=False)
        export.status, export.ready_at = ExportStatus.READY.value, timezone.now()
        export.expires_at = export.ready_at + LINK_VALIDITY
    except Exception:
        logger.exception("Falha a gerar a exportação %s", export_id)
        export.status = ExportStatus.FAILED.value
    export.save()
    return export


def _csv(rows: list[dict]) -> str:
    out = io.StringIO()
    if rows:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict | list) else v for k, v in row.items()}
            )
    return out.getvalue()


def signed_token(export: DataExport) -> str:
    return signing.dumps({"export": str(export.pk)}, salt=SIGNING_SALT)


def resolve_token(token: str) -> DataExport:
    """URL assinada, válida 24 h (PRD-01.7)."""
    try:
        payload = signing.loads(token, salt=SIGNING_SALT, max_age=LINK_VALIDITY)
    except signing.SignatureExpired as exc:
        raise DomainError("O link expirou. Peça uma nova exportação.", "export_link_expired") from exc
    except signing.BadSignature as exc:
        raise DomainError("Link inválido.", "export_link_invalid") from exc
    export = DataExport.objects.filter(pk=payload.get("export"), status=ExportStatus.READY.value).first()
    if export is None or (export.expires_at and export.expires_at < timezone.now()):
        raise DomainError("O link expirou. Peça uma nova exportação.", "export_link_expired")
    return export


def purge_expired(now=None) -> int:
    now = now or timezone.now()
    count = 0
    for export in DataExport.objects.filter(expires_at__lt=now).exclude(file=""):
        export.file.delete(save=False)
        export.file = ""
        export.save(update_fields=["file", "updated_at"])
        count += 1
    return count
