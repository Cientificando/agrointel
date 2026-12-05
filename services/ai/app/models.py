"""Interface `Model` e implementações (ADR-014)."""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import numpy as np
from PIL import Image

INPUT_SIZE = 224

# Rótulos do FakeModel: códigos já existentes no catálogo de pragas da plataforma.
FAKE_LABELS = (
    "lagarta-do-cartucho",
    "tuta-absoluta",
    "mosca-da-fruta",
    "ferrugem-do-feijao",
    "mildio-do-tomateiro",
    "saudavel",
)


@dataclass(frozen=True)
class Prediction:
    pest_code: str | None
    confidence: float
    model_version: str


@runtime_checkable
class Model(Protocol):
    version: str

    def predict(self, image: Image.Image, crop: str | None = None) -> Prediction: ...


def to_tensor(image: Image.Image) -> np.ndarray:
    """RGB 224 × 224, float32 no intervalo 0–255, forma (1, 224, 224, 3)."""
    rgb = image.convert("RGB").resize((INPUT_SIZE, INPUT_SIZE), Image.Resampling.BILINEAR)
    return np.asarray(rgb, dtype=np.float32)[np.newaxis, ...]


class FakeModel:
    """Só para testes: resultado determinístico a partir do hash dos píxeis."""

    version = "fake-1"

    def predict(self, image: Image.Image, crop: str | None = None) -> Prediction:
        digest = hashlib.sha256(image.convert("RGB").tobytes()).digest()
        label = FAKE_LABELS[digest[0] % len(FAKE_LABELS)]
        confidence = round(digest[1] / 255, 4)
        return Prediction(pest_code=label, confidence=confidence, model_version=self.version)


class OnnxModel:
    """Modelo exportado pelo treino (`training/`), servido com onnxruntime."""

    def __init__(self, path: str, version: str = "", session: Any = None, labels: list[str] | None = None) -> None:
        model_file = Path(path)
        if session is None:
            import onnxruntime  # dependência opcional, só com modelo real

            session = onnxruntime.InferenceSession(str(model_file), providers=["CPUExecutionProvider"])
        if labels is None:
            labels_file = model_file.with_name("labels.txt")
            labels = [line.strip() for line in labels_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.session, self.labels = session, labels
        self.version = version or model_file.stem
        self.input_name = session.get_inputs()[0].name

    def predict(self, image: Image.Image, crop: str | None = None) -> Prediction:
        scores = np.asarray(self.session.run(None, {self.input_name: to_tensor(image)})[0][0], dtype=np.float64)
        if scores.min() < 0 or not np.isclose(scores.sum(), 1.0, atol=1e-3):  # logits → probabilidades
            exp = np.exp(scores - scores.max())
            scores = exp / exp.sum()
        index = int(scores.argmax())
        return Prediction(
            pest_code=self.labels[index], confidence=round(float(scores[index]), 4), model_version=self.version
        )


def load_model(model_path: str, version: str = "") -> Model | None:
    """Sem MODEL_PATH não há modelo: o serviço responde 503 e o Django envia o caso ao técnico."""
    if not model_path:
        return None
    if model_path == "fake":
        return FakeModel()
    if Path(model_path).suffix.lower() != ".onnx":
        raise ValueError("MODEL_PATH tem de apontar para um ficheiro .onnx (o .tflite é para a app).")
    return OnnxModel(model_path, version)
