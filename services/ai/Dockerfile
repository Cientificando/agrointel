FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
RUN useradd --create-home --shell /usr/sbin/nologin ai

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt onnxruntime==1.32.0

COPY app/ app/
USER ai
EXPOSE 8001
# MODEL_PATH aponta para o .onnx montado em /models (com labels.txt ao lado); AI_SERVICE_TOKEN é obrigatório.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2"]
