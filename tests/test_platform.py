import pytest

pytestmark = pytest.mark.django_db


def test_health(client):
    r = client.get("/health/")
    assert r.status_code == 200 and r.json()["database"] is True


def test_home_renders_brand(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Intelig\xc3\xaancia para quem cultiva" in r.content


def test_openapi_schema_prd_08_5(client):
    r = client.get("/api/schema/")
    assert r.status_code == 200
    assert b"AgroIntel API" in r.content
