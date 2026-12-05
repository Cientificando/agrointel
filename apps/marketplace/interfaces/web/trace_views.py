import segno
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse

from apps.core.domain import flags
from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import flag_required
from apps.marketplace.application import traceability


def _lot(code: str):
    try:
        return traceability.public_view(code)
    except DomainError as exc:
        raise Http404 from exc


@flag_required(flags.TRACEABILITY)
def trace_page(request, code: str):
    """Página pública do lote (PRD-10.1), sem login."""
    return render(request, "marketplace/trace.html", {"lot": _lot(code)})


@flag_required(flags.TRACEABILITY)
def trace_qr(request, code: str):
    lot = _lot(code)
    url = request.build_absolute_uri(reverse("web:trace", args=[lot.code]))
    svg = segno.make(url, error="m").svg_inline(scale=6, dark="#0B1D2E")
    return HttpResponse(svg, content_type="image/svg+xml")
