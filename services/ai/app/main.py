"""API do serviço de IA: POST /predict e GET /health (AG-04 §1, ADR-014)."""

import hmac
import io

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .config import ALLOWED_CONTENT_TYPES, Settings
from .models import Model, load_model


def create_app(settings: Settings | None = None, model: Model | None = None) -> FastAPI:
    settings = settings or Settings()
    model = model if model is not None else load_model(settings.model_path, settings.model_version)
    app = FastAPI(title="AgroIntel · Serviço de IA", version="1.0.0")

    def require_token(authorization: str = Header(default="")) -> None:
        """PRD-04.7: sem o token partilhado o serviço recusa o pedido."""
        expected = settings.token
        received = authorization.removeprefix("Bearer ").strip()
        if not expected or not received or not hmac.compare_digest(received, expected):
            raise HTTPException(status_code=401, detail="Token do serviço em falta ou inválido.")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "model_loaded": model is not None, "model_version": model.version if model else None}

    @app.post("/predict", dependencies=[Depends(require_token)])
    async def predict(image: UploadFile = File(...), crop: str = Form(default="")) -> dict:
        if model is None:
            raise HTTPException(status_code=503, detail="Nenhum modelo carregado.")
        data = await image.read(settings.max_image_bytes + 1)
        if len(data) > settings.max_image_bytes:
            raise HTTPException(status_code=413, detail="Imagem demasiado grande (máximo 8 MB).")
        if image.content_type not in ALLOWED_CONTENT_TYPES and image.content_type != "application/octet-stream":
            raise HTTPException(status_code=415, detail="Formato não suportado (JPEG, PNG ou WebP).")
        try:
            with Image.open(io.BytesIO(data)) as probe:  # validação pelo conteúdo, não pela extensão
                probe.verify()
            picture = Image.open(io.BytesIO(data))
            if picture.format not in {"JPEG", "PNG", "WEBP"}:
                raise HTTPException(status_code=415, detail="Formato não suportado (JPEG, PNG ou WebP).")
        except (UnidentifiedImageError, OSError, SyntaxError) as exc:
            raise HTTPException(status_code=422, detail="O ficheiro não é uma imagem válida.") from exc
        result = model.predict(picture, crop or None)
        return {"pest_code": result.pest_code, "confidence": result.confidence, "model_version": result.model_version}

    return app


app = create_app()
