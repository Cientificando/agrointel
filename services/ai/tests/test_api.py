import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.main import create_app
from app.models import FakeModel, Model, OnnxModel, load_model, to_tensor

TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def jpeg(color=(46, 157, 91), size=(64, 48), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def client():
    return TestClient(create_app(Settings(token=TOKEN), model=FakeModel()))


def post(client, data, headers=AUTH, content_type="image/jpeg", crop="milho"):
    return client.post("/predict", files={"image": ("f.jpg", data, content_type)}, data={"crop": crop}, headers=headers)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model_loaded": True, "model_version": "fake-1"}


def test_predict_contract(client):
    r = post(client, jpeg())
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"pest_code", "confidence", "model_version"}
    assert 0 <= body["confidence"] <= 1 and body["model_version"] == "fake-1"
    assert post(client, jpeg()).json() == body  # determinístico


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer errado"}, {"Authorization": ""}])
def test_requests_without_valid_token_are_refused_prd_04_7(client, headers):
    assert post(client, jpeg(), headers=headers).status_code == 401


def test_service_without_configured_token_refuses_everything_prd_04_7():
    c = TestClient(create_app(Settings(token=""), model=FakeModel()))
    assert post(c, jpeg(), headers={"Authorization": "Bearer "}).status_code == 401


def test_image_validation(client):
    assert post(client, b"isto nao e uma imagem").status_code == 422
    assert post(client, jpeg(), content_type="text/plain").status_code == 415
    assert post(client, jpeg(fmt="GIF"), content_type="image/png").status_code == 415
    assert post(client, jpeg(fmt="PNG"), content_type="image/png").status_code == 200
    small = TestClient(create_app(Settings(token=TOKEN, max_image_bytes=100), model=FakeModel()))
    assert post(small, jpeg()).status_code == 413


def test_no_model_returns_503():
    c = TestClient(create_app(Settings(token=TOKEN, model_path=""), model=None))
    assert c.get("/health").json()["model_loaded"] is False
    assert post(c, jpeg()).status_code == 503


class FakeSession:
    def __init__(self, scores):
        self.scores = scores
        self.inputs = []

    def get_inputs(self):
        return [type("I", (), {"name": "input"})()]

    def run(self, outputs, feed):
        self.inputs.append(feed["input"])
        return [np.array([self.scores], dtype=np.float32)]


@pytest.mark.parametrize("scores", [[0.1, 0.7, 0.2], [0.5, 3.0, -1.0]])
def test_onnx_model_with_simulated_session(scores):
    session = FakeSession(scores)
    model = OnnxModel("modelo-v1.onnx", session=session, labels=["a", "b", "c"])
    assert isinstance(model, Model)
    result = model.predict(Image.new("RGB", (300, 200)))
    assert result.pest_code == "b" and 0.5 < result.confidence <= 1 and result.model_version == "modelo-v1"
    assert session.inputs[0].shape == (1, 224, 224, 3) and session.inputs[0].dtype == np.float32


def test_onnx_labels_file_and_loader(tmp_path):
    (tmp_path / "labels.txt").write_text("x\n\ny\n", encoding="utf-8")
    model = OnnxModel(str(tmp_path / "m.onnx"), version="v2", session=FakeSession([0.9, 0.1]))
    assert model.labels == ["x", "y"] and model.version == "v2"
    assert load_model("") is None
    assert isinstance(load_model("fake"), FakeModel)
    with pytest.raises(ValueError):
        load_model("modelo.tflite")


def test_tensor_range():
    tensor = to_tensor(Image.new("L", (10, 10), 255))
    assert tensor.max() == 255.0 and tensor.shape == (1, 224, 224, 3)
