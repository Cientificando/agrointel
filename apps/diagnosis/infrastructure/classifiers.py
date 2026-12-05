"""Implementações da porta Classifier (ADR-006)."""

import json
import urllib.request
import uuid
from typing import IO

from django.conf import settings
from django.utils.module_loading import import_string

from apps.diagnosis.domain.ports import Classifier, Prediction


class HeuristicStubClassifier:
    """Classificador de desenvolvimento: confiança zero.

    Sem modelo real, todo o diagnóstico vai para o técnico em vez de dar ao
    produtor uma resposta inventada.
    """

    version = "stub-0"

    def predict(self, image: IO[bytes], crop_code: str | None = None) -> Prediction:
        return Prediction(pest_code=None, confidence=0.0, model_version=self.version)


class RemoteHTTPClassifier:
    """Chama o serviço de IA (FastAPI) em POST multipart para DIAGNOSIS_SERVICE_URL."""

    def __init__(self, url: str | None = None, timeout: float = 15.0, token: str | None = None) -> None:
        self.url = url or settings.DIAGNOSIS_SERVICE_URL
        self.token = settings.AI_SERVICE_TOKEN if token is None else token
        if not self.url.startswith(("http://", "https://")):
            raise ValueError("DIAGNOSIS_SERVICE_URL tem de ser um URL http(s).")
        self.timeout = timeout

    def predict(self, image: IO[bytes], crop_code: str | None = None) -> Prediction:
        boundary = uuid.uuid4().hex
        body = (
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="crop"\r\n\r\n{crop_code or ""}\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="image.jpg"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode()
            + image.read()
            + f"\r\n--{boundary}--\r\n".encode()
        )
        request = urllib.request.Request(  # noqa: S310 - esquema validado em __init__
            self.url,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Authorization": f"Bearer {self.token}",  # PRD-04.7
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310
            payload = json.loads(response.read())
        return Prediction(
            pest_code=payload.get("pest_code"),
            confidence=float(payload.get("confidence", 0.0)),
            model_version=str(payload.get("model_version", "remote")),
        )


def get_classifier() -> Classifier:
    classifier = import_string(settings.DIAGNOSIS_CLASSIFIER)()
    if not isinstance(classifier, Classifier):
        raise TypeError(f"{settings.DIAGNOSIS_CLASSIFIER} não implementa a porta Classifier.")
    return classifier
