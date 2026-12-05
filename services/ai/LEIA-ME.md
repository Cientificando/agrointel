# Serviço de IA da AgroIntel

FastAPI com `POST /predict` (multipart `image`, `crop`) → `{pest_code, confidence, model_version}` e `GET /health` (ADR-006, ADR-014).

```powershell
cd services/ai
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements-dev.txt
$env:AI_SERVICE_TOKEN = "um-valor-aleatorio"; $env:MODEL_PATH = "fake"   # "fake" só para ensaios
uvicorn app.main:app --port 8001
pytest; ruff check .
```

- `AI_SERVICE_TOKEN` (obrigatório): o Django envia-o em `Authorization: Bearer …` (mesma variável no `.env` do Django).
- `MODEL_PATH`: ficheiro `.onnx` exportado pelo treino (`training/`), com `labels.txt` na mesma pasta. Sem modelo, `/predict` responde 503 e o Django manda o diagnóstico para o técnico (PRD-04.6).
- `MODEL_VERSION`: opcional; por omissão, o nome do ficheiro.
- Para servir um modelo real é preciso `onnxruntime` (já incluído na imagem Docker).
