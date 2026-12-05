import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from PIL import Image

from apps.diagnosis.application import services
from apps.diagnosis.domain.ports import Classifier, Prediction
from apps.diagnosis.models import Diagnosis, Pest, Treatment
from tests.conftest import auth

pytestmark = pytest.mark.django_db


def image_file(name="folha.jpg") -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (46, 157, 91)).save(buf, format="JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


class FixedClassifier:
    def __init__(self, code, confidence):
        self.code, self.confidence = code, confidence

    def predict(self, image, crop_code=None):
        return Prediction(pest_code=self.code, confidence=self.confidence, model_version="test-1")


class BrokenClassifier:
    def predict(self, image, crop_code=None):
        raise ConnectionError("serviço em baixo")


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def test_port_is_runtime_checkable():
    assert isinstance(FixedClassifier("x", 1), Classifier)


def test_stub_sends_everything_to_review_prd_04_3(api, farmer):
    auth(api, farmer)
    r = api.post("/api/v1/diagnosis/", {"image": image_file(), "crop": "milho"}, format="multipart")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["status"] == "pending_review" and body["treatments"] == [] and body["model_version"] == "stub-0"


def test_high_confidence_known_pest_is_auto_with_treatments_prd_04_2(farmer):
    pest = Pest.objects.get(code="lagarta-do-cartucho")
    Treatment.objects.create(
        pest=pest, title="Controlo biológico", instructions="Aplicar Bt conforme ficha.", validated_by="Eng. Teste"
    )
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    services.run_diagnosis(d, classifier=FixedClassifier("lagarta-do-cartucho", 0.93))
    d.refresh_from_db()
    assert d.status == "auto" and d.predicted_pest == pest and str(d.confidence) == "0.9300"


def test_low_confidence_goes_to_review(farmer):
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    services.run_diagnosis(d, classifier=FixedClassifier("lagarta-do-cartucho", 0.42))
    assert d.status == "pending_review"


def test_classifier_failure_does_not_block_prd_04_6(farmer):
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    services.run_diagnosis(d, classifier=BrokenClassifier())
    assert d.status == "pending_review"


def test_image_size_limit_prd_04_1(api, farmer, settings):
    from apps.diagnosis.domain import rules

    auth(api, farmer)
    original = rules.MAX_IMAGE_BYTES
    rules.MAX_IMAGE_BYTES = 10
    try:
        r = api.post("/api/v1/diagnosis/", {"image": image_file()}, format="multipart")
    finally:
        rules.MAX_IMAGE_BYTES = original
    assert r.status_code == 400 and r.json()["code"] == "image_too_large"


def test_review_queue_requires_agronomist_prd_04_4(api, farmer, agronomist):
    auth(api, farmer)
    assert api.get("/api/v1/diagnosis/review-queue/").status_code == 403
    auth(api, agronomist)
    assert api.get("/api/v1/diagnosis/review-queue/").status_code == 200


def test_agronomist_review_flow_prd_04_5(api, farmer, agronomist):
    auth(api, farmer)
    did = api.post("/api/v1/diagnosis/", {"image": image_file()}, format="multipart").json()["id"]
    auth(api, agronomist)
    queue = api.get("/api/v1/diagnosis/review-queue/").json()
    assert queue["count"] == 1
    r = api.post(
        f"/api/v1/diagnosis/{did}/review/", {"pest": "ferrugem-do-feijao", "notes": "Pústulas típicas."}, format="json"
    )
    assert r.status_code == 200 and r.json()["status"] == "corrected"
    assert r.json()["pest"]["code"] == "ferrugem-do-feijao"


def test_diagnoses_isolated(api, farmer, other_farmer):
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    auth(api, other_farmer)
    assert api.get(f"/api/v1/diagnosis/{d.id}/").status_code == 404


def test_chemical_treatment_requires_safety_notes_prd_02_3():
    pest = Pest.objects.get(code="tuta-absoluta")
    with pytest.raises(IntegrityError), transaction.atomic():
        Treatment.objects.create(
            pest=pest, title="Inseticida", instructions="...", is_chemical=True, validated_by="Eng."
        )


def test_remote_classifier_sends_shared_token_prd_04_7(monkeypatch, settings):
    import json as _json

    from apps.diagnosis.infrastructure import classifiers

    seen = {}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        seen["auth"] = request.get_header("Authorization")
        return Resp(_json.dumps({"pest_code": "saudavel", "confidence": 0.91, "model_version": "m1"}).encode())

    settings.AI_SERVICE_TOKEN = "segredo"
    monkeypatch.setattr(classifiers.urllib.request, "urlopen", fake_urlopen)
    prediction = classifiers.RemoteHTTPClassifier(url="http://ai:8001/predict").predict(io.BytesIO(b"x"), "milho")
    assert seen["auth"] == "Bearer segredo"
    assert prediction.pest_code == "saudavel" and prediction.model_version == "m1"


def test_ai_service_down_does_not_block_prd_04_8(farmer, monkeypatch):
    from apps.diagnosis.infrastructure import classifiers

    def down(request, timeout):
        raise ConnectionRefusedError("serviço em baixo")

    monkeypatch.setattr(classifiers.urllib.request, "urlopen", down)
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    services.run_diagnosis(d, classifier=classifiers.RemoteHTTPClassifier(url="http://ai:8001/predict", token="t"))
    assert d.status == "pending_review"
