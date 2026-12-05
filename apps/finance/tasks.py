from celery import shared_task

from apps.finance.application import insurance


@shared_task(name="finance.check_insurance_policies")
def check_insurance_policies() -> int:
    """F3.3: verificação diária do gatilho das apólices terminadas (idempotente)."""
    return insurance.check_policies()
