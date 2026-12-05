from django.utils.translation import gettext
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from apps.core.domain.errors import DomainError


def api_exception_handler(exc, context):
    """Converte DomainError em 400 com o formato de erro do AG-03 §4."""
    if isinstance(exc, DomainError):
        return Response(
            {"detail": gettext(exc.message), "code": exc.code},
            status=getattr(exc, "http_status", status.HTTP_400_BAD_REQUEST),
        )
    return exception_handler(exc, context)
