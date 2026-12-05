"""Testes unitários de domínio: sem base de dados (AG-03 §5)."""

from datetime import date
from decimal import Decimal

import pytest

from apps.accounts.domain.rules import ensure_self_service, normalize_phone
from apps.core.domain.enums import DataSource
from apps.core.domain.errors import DomainError
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.diagnosis.domain.rules import decide_status, review_outcome, treatments_visible
from apps.farms.domain.rules import validate_area, validate_coordinates, validate_geojson_polygon
from apps.marketplace.domain.rules import ensure_can_offer, ensure_can_publish, parties
from apps.prices.domain.rules import summarize
from apps.seasons.domain.rules import compute_metrics, ensure_can_harvest, validate_dates

SQUARE = {"type": "Polygon", "coordinates": [[[15.7, -12.7], [15.8, -12.7], [15.8, -12.8], [15.7, -12.7]]]}


def test_labeled_enum_behaves_as_string():
    assert DataSource.AGENT == "agent"
    assert str(DataSource.AGENT) == "agent"
    assert ("agent", "Agente de campo") in DataSource.choices()


@pytest.mark.parametrize("raw", ["923456789", "244923456789", "+244923456789", "00244 923 456 789"])
def test_phone_normalization_prd_01_1(raw):
    assert normalize_phone(raw) == "+244923456789"


@pytest.mark.parametrize("raw", ["", "823456789", "+351912345678", "92345678"])
def test_invalid_phone_rejected_prd_01_1(raw):
    with pytest.raises(DomainError):
        normalize_phone(raw)


def test_technical_accounts_not_self_service_prd_01_2():
    ensure_self_service("farmer")
    with pytest.raises(DomainError):
        ensure_self_service("agronomist")


def test_plot_area_must_be_positive_prd_03_2():
    validate_area(Decimal("0.5"))
    with pytest.raises(DomainError):
        validate_area(Decimal("0"))


def test_geojson_polygon_validation_prd_03_2():
    validate_geojson_polygon(SQUARE)
    validate_geojson_polygon(None)
    open_ring = {"type": "Polygon", "coordinates": [[[15.7, -12.7], [15.8, -12.7], [15.8, -12.8], [15.9, -12.9]]]}
    with pytest.raises(DomainError):
        validate_geojson_polygon(open_ring)
    with pytest.raises(DomainError):
        validate_geojson_polygon({"type": "Point", "coordinates": [15.7, -12.7]})


def test_coordinates_must_be_in_angola():
    validate_coordinates(Decimal("-12.77"), Decimal("15.73"))  # Huambo
    with pytest.raises(DomainError):
        validate_coordinates(Decimal("38.7"), Decimal("-9.1"))  # Lisboa
    with pytest.raises(DomainError):
        validate_coordinates(Decimal("-12.77"), None)


def test_harvest_date_after_planting_prd_03_4():
    validate_dates(date(2026, 11, 1), date(2027, 3, 1))
    with pytest.raises(DomainError):
        validate_dates(date(2027, 3, 1), date(2026, 11, 1))


def test_no_harvest_on_lost_season_rd_04():
    ensure_can_harvest("active")
    with pytest.raises(DomainError):
        ensure_can_harvest("lost")


def test_season_metrics_prd_03_7():
    m = compute_metrics(
        area_ha=Decimal("2"), total_cost_kz=Decimal("150000"), harvested_kg=Decimal("3000"), lost_kg=Decimal("600")
    )
    assert m.yield_kg_per_ha == Decimal("1500.00")
    assert m.cost_per_ha_kz == Decimal("75000.00")
    assert m.cost_per_kg_kz == Decimal("50.00")
    assert m.loss_rate == Decimal("0.1667")


def test_season_metrics_without_harvest():
    m = compute_metrics(
        area_ha=Decimal("1"), total_cost_kz=Decimal("1000"), harvested_kg=Decimal("0"), lost_kg=Decimal("0")
    )
    assert m.cost_per_kg_kz is None and m.loss_rate is None


def test_diagnosis_decision_policy_prd_04_3():
    assert decide_status(confidence=0.91, pest_known=True, threshold=0.7) == DiagnosisStatus.AUTO
    assert decide_status(confidence=0.69, pest_known=True, threshold=0.7) == DiagnosisStatus.PENDING_REVIEW
    assert decide_status(confidence=0.99, pest_known=False, threshold=0.7) == DiagnosisStatus.PENDING_REVIEW
    assert not treatments_visible("pending_review")
    assert treatments_visible("confirmed")


def test_review_outcome_prd_04_5():
    assert review_outcome(predicted_pest_id=1, reviewed_pest_id=1) == DiagnosisStatus.CONFIRMED
    assert review_outcome(predicted_pest_id=None, reviewed_pest_id=1) == DiagnosisStatus.CORRECTED


def test_publish_rules_by_account_type_rd_05():
    ensure_can_publish("product", "farmer")
    ensure_can_publish("input", "supplier")
    ensure_can_publish("demand", "buyer")
    with pytest.raises(DomainError):
        ensure_can_publish("product", "supplier")


def test_cannot_offer_on_own_listing_prd_07_3():
    with pytest.raises(DomainError):
        ensure_can_offer(listing_owner_id=1, listing_status="active", author_id=1)


def test_parties_follow_listing_kind_rd_07():
    assert parties("product", listing_owner="P", offer_author="C") == ("P", "C")
    assert parties("demand", listing_owner="C", offer_author="P") == ("P", "C")


def test_price_summary_prd_06_2():
    s = summarize([Decimal("200"), Decimal("250"), Decimal("300"), Decimal("400")])
    assert (s.count, s.minimum, s.median, s.maximum) == (4, Decimal("200"), Decimal("275.00"), Decimal("400"))
    assert summarize([]).count == 0
