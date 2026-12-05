"""Configuração por variáveis de ambiente (nunca segredos no código)."""

import os
from dataclasses import dataclass, field

MAX_IMAGE_BYTES = 8 * 1024 * 1024
ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


@dataclass(frozen=True)
class Settings:
    token: str = field(default_factory=lambda: os.environ.get("AI_SERVICE_TOKEN", ""))
    model_path: str = field(default_factory=lambda: os.environ.get("MODEL_PATH", ""))
    model_version: str = field(default_factory=lambda: os.environ.get("MODEL_VERSION", ""))
    max_image_bytes: int = MAX_IMAGE_BYTES
