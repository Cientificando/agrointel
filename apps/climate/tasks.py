from celery import shared_task

from apps.climate.application import services


@shared_task(name="climate.evaluate_weather_alerts")
def evaluate_weather_alerts() -> int:
    """Tarefa periódica (de 6 em 6 horas, AG-02 §5). Idempotente por regra, exploração e dia."""
    return services.run_weather_alerts()
