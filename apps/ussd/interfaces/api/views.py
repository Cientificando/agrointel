import hmac

from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.core.application.flags import is_enabled
from apps.core.domain import flags
from apps.core.interfaces.web.ratelimit import hit
from apps.ussd.application import services


def _valid_token(request) -> bool:
    expected = settings.USSD_TOKEN
    received = request.headers.get("X-USSD-Token") or request.GET.get("token", "")
    return bool(expected) and hmac.compare_digest(received, expected)


@csrf_exempt
@require_POST
def ussd_webhook(request):
    """ADR-017: formulário do agregador → `CON`/`END` em texto simples."""
    if not is_enabled(flags.USSD):
        raise Http404
    if not _valid_token(request):
        return HttpResponse("END Pedido não autorizado.", status=403, content_type="text/plain; charset=utf-8")
    if hit(f"ussd:{request.META.get('REMOTE_ADDR', '')}", limit=300, window_seconds=60):
        return HttpResponse(
            "END Serviço ocupado. Tente mais tarde.", status=429, content_type="text/plain; charset=utf-8"
        )
    session_id, phone = request.POST.get("sessionId", ""), request.POST.get("phoneNumber", "")
    if not session_id or not phone:
        return HttpResponse("END Pedido inválido.", status=400, content_type="text/plain; charset=utf-8")
    reply = services.handle(session_id=session_id, phone=phone, text=request.POST.get("text", ""))
    return HttpResponse(reply.render(), content_type="text/plain; charset=utf-8")
