"""Regras de produção puras (AG-01: RD-01, PRD-03.2, PRD-03.3)."""

from decimal import Decimal

from apps.core.domain.errors import DomainError

# Caixa envolvente aproximada de Angola (inclui Cabinda), em graus decimais.
ANGOLA_LAT = (Decimal("-18.1"), Decimal("-4.3"))
ANGOLA_LON = (Decimal("11.6"), Decimal("24.1"))


def validate_area(area_ha: Decimal) -> None:
    if area_ha is None or area_ha <= 0:
        raise DomainError("A área da parcela tem de ser maior que zero.", "invalid_area")


def validate_coordinates(lat: Decimal | None, lon: Decimal | None) -> None:
    if lat is None and lon is None:
        return
    if lat is None or lon is None:
        raise DomainError("Indique latitude e longitude em conjunto.", "invalid_coordinates")
    if not (ANGOLA_LAT[0] <= lat <= ANGOLA_LAT[1] and ANGOLA_LON[0] <= lon <= ANGOLA_LON[1]):
        raise DomainError("As coordenadas estão fora de Angola.", "coordinates_out_of_bounds")


def validate_geojson_polygon(value: dict | None) -> None:
    """GeoJSON Polygon com anel exterior fechado de pelo menos 4 pontos."""
    if value in (None, {}):
        return
    if not isinstance(value, dict) or value.get("type") != "Polygon":
        raise DomainError("A geometria deve ser um GeoJSON do tipo Polygon.", "invalid_geometry")
    rings = value.get("coordinates")
    if not isinstance(rings, list) or not rings or not isinstance(rings[0], list):
        raise DomainError("Polígono sem coordenadas.", "invalid_geometry")
    outer = rings[0]
    if len(outer) < 4:
        raise DomainError("O anel exterior precisa de pelo menos 4 pontos.", "invalid_geometry")
    if outer[0] != outer[-1]:
        raise DomainError("O polígono tem de ser fechado (primeiro ponto = último).", "invalid_geometry")
    for point in outer:
        if not (isinstance(point, list) and len(point) >= 2):
            raise DomainError("Cada ponto deve ser [longitude, latitude].", "invalid_geometry")
        lon, lat = point[0], point[1]
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise DomainError("Coordenadas fora dos limites.", "invalid_geometry")


def validate_municipality_in_province(municipality_province_id, province_id) -> None:
    if municipality_province_id is not None and municipality_province_id != province_id:
        raise DomainError("O município não pertence à província indicada.", "municipality_mismatch")
