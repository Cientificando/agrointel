"""Textos das notificações, em português claro (AG-08 §7: tom direto e prático).

Só mecanismo e mensagens de sistema: nenhum conteúdo agronómico é escrito aqui.
"""

TEMPLATES: dict[str, str] = {
    "diagnosis_reviewed": "O seu diagnóstico foi revisto por um técnico: {pest_name}. Veja os detalhes na AgroIntel.",
    "offer_accepted": "A sua proposta para «{listing_title}» foi aceite. A encomenda foi criada.",
    "weather_alert": "{message}",
    "pest_pressure": "{message}",
    "otp": "AgroIntel: o seu código é {code}. É válido durante 10 minutos. Não o partilhe.",
    "export_ready": "A exportação dos seus dados está pronta. O link é válido durante 24 horas.",
    "generic": "{message}",
}


def render(template: str, context: dict) -> str:
    pattern = TEMPLATES.get(template, TEMPLATES["generic"])
    try:
        return pattern.format(**context)
    except (KeyError, IndexError):
        return str(context.get("message", ""))
