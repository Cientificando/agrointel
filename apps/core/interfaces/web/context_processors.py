from .navigation import nav_for


def navigation(request) -> dict:
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    items = nav_for(user, getattr(request, "nav_section", ""))
    from apps.messaging.models import Notification

    unread = Notification.objects.filter(recipient=user, channel="in_app", read_at__isnull=True).count()
    for item in items:
        item["badge"] = unread if item["section"] == "notificacoes" and unread else None
    return {"nav_items": items}
