FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models/hf \
    PROPBOT_MODEL_CACHE_DIR=/models/hf

RUN useradd --system --uid 1000 --create-home --home-dir /home/propbot propbot

WORKDIR /app
COPY requirements.txt requirements-ml.txt ./
# CPU-only PyTorch keeps the image small; the reference server has no GPU (Section 2.7).
RUN pip install --no-cache-dir torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt -r requirements-ml.txt \
    && python -m spacy download en_core_web_trf

COPY . .
RUN mkdir -p /vault /models /var/log/propbot \
    && chown -R propbot:propbot /vault /models /var/log/propbot \
    && chmod 700 /vault \
    && chmod +x docker-entrypoint.sh

USER propbot
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
