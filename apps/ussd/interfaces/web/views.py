import uuid

from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render

from apps.core.domain import flags
from apps.core.interfaces.web.decorators import flag_required
from apps.ussd.application import services


@flag_required(flags.USSD)
@staff_member_required
def simulator(request):
    """Simulador USSD para a equipa (F3.6)."""
    phone = request.POST.get("phone", "")
    text = request.POST.get("text", "")
    session = request.POST.get("session") or f"sim-{uuid.uuid4().hex[:12]}"
    response = None
    if request.method == "POST" and phone:
        response = services.handle(session_id=session, phone=phone, text=text).render()
    return render(
        request, "ussd/simulator.html", {"phone": phone, "text": text, "session": session, "response": response}
    )
