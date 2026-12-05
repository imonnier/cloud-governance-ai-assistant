FROM python:3.11-slim

WORKDIR /app

COPY requirements-backend.txt .
RUN pip install --no-cache-dir -r requirements-backend.txt && \
    python -c "import nltk; [nltk.download(r, quiet=True) for r in ('punkt', 'punkt_tab', 'stopwords')]"

COPY src/ ./src/
COPY artifacts/ ./artifacts/
COPY api.py .

RUN chmod -R 777 /app

EXPOSE 7860

CMD ["gunicorn", "--bind", "0.0.0.0:7860", "--workers", "1", "--threads", "4", "--timeout", "120", "api:app"]
