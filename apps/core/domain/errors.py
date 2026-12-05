class DomainError(Exception):
    """Violação de uma regra de domínio (AG-01 §3).

    A camada de interface converte-a em HTTP 400 com
    `{"detail": <mensagem>, "code": <código>}`.
    """

    http_status = 400

    def __init__(self, message: str, code: str = "domain_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class RateLimited(DomainError):
    """Limite de pedidos de negócio excedido (ex.: OTP, assistente). A API devolve 429."""

    http_status = 429
