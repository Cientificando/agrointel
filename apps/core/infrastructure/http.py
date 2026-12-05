"""Transporte HTTP mínimo para os adaptadores externos (só biblioteca padrão).

Os adaptadores recebem o transporte por injeção; os testes passam um transporte
simulado e nunca usam a rede (CLAUDE.md §10).
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

Transport = Callable[..., tuple[int, Any]]


def request_json(
    method: str,
    url: str,
    *,
    payload: Any = None,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    form: bool = False,
    timeout: float = 10.0,
) -> tuple[int, Any]:
    """Devolve (código HTTP, corpo JSON ou None). Erros HTTP não levantam exceção."""
    if not url.startswith(("http://", "https://")):
        raise ValueError("Só são permitidos URLs http(s).")
    if params:
        url = f"{url}{'&' if '?' in url else '?'}{urllib.parse.urlencode(params, doseq=True)}"
    data: bytes | None = None
    all_headers = {"Accept": "application/json", **(headers or {})}
    if payload is not None:
        if form:
            data = urllib.parse.urlencode(payload).encode()
            all_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:
            data = json.dumps(payload).encode()
            all_headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, headers=all_headers, method=method)  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - esquema validado acima
            body = response.read()
            return response.status, _parse(body)
    except urllib.error.HTTPError as exc:
        return exc.code, _parse(exc.read() or b"")


def _parse(body: bytes) -> Any:
    if not body:
        return None
    try:
        return json.loads(body)
    except ValueError:
        return None


def request_bytes(
    url: str, *, headers: dict[str, str] | None = None, timeout: float = 20.0, max_bytes: int = 10 * 1024 * 1024
) -> tuple[int, bytes]:
    """GET binário (ex.: ficheiros de media). Corta em `max_bytes` + 1 para o chamador poder recusar."""
    if not url.startswith(("http://", "https://")):
        raise ValueError("Só são permitidos URLs http(s).")
    request = urllib.request.Request(url, headers=headers or {}, method="GET")  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - esquema validado acima
            return response.status, response.read(max_bytes + 1)
    except urllib.error.HTTPError as exc:
        return exc.code, b""
