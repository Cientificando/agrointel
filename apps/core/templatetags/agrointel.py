"""Formatação de números para a interface (AG-06 §1: «1 250 kg», vírgula decimal)."""

from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()
NBSP = " "


@register.filter
def num(value, places=None) -> str:
    """1500.5 → «1 500,50». Sem valor → «—». `places` fixa as casas decimais."""
    if value is None or value == "":
        return "—"
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    if places not in (None, ""):
        number = number.quantize(Decimal(1).scaleb(-int(places)))
    text = format(number, ",f")
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", NBSP)
