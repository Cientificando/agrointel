from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.interfaces.web.decorators import profile_required
from apps.core.interfaces.web.navigation import EVERYONE
from apps.messaging.application import services
from apps.messaging.domain.enums import Channel
from apps.messaging.models import Notification


@profile_required(EVERYONE, "notificacoes")
def notifications(request):
    items = Notification.objects.filter(recipient=request.user, channel=Channel.IN_APP.value)[:50]
    return render(request, "messaging/notifications.html", {"items": items})


@require_POST
@profile_required(EVERYONE, "notificacoes")
def mark_read(request, pk):
    """PRD-14.3. Com HTMX devolve só o item atualizado."""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    services.mark_read(user=request.user, notification=notification)
    if request.headers.get("HX-Request"):
        return render(request, "messaging/_item.html", {"n": notification})
    return redirect("web:notifications")


@require_POST
@profile_required(EVERYONE, "notificacoes")
def mark_all_read(request):
    services.mark_all_read(user=request.user)
    return redirect("web:notifications")
