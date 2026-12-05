from celery import shared_task

from apps.sync.application import exports


@shared_task(name="sync.build_data_export")
def build_data_export(export_id: str) -> str:
    from apps.sync.interfaces.api.entities import HANDLERS

    return exports.build(export_id, HANDLERS).status


@shared_task(name="sync.purge_expired_exports")
def purge_expired_exports() -> int:
    return exports.purge_expired()
