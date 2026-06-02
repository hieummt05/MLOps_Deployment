FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .

ARG PIP_INDEX_URL=https://pypi.org/simple
RUN python -m pip install --no-cache-dir --upgrade pip && \
    python -m pip install --no-cache-dir \
        --default-timeout=300 \
        --retries 10 \
        --index-url "${PIP_INDEX_URL}" \
        -r requirements.txt

COPY service.py .

EXPOSE 8085
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8085/health').read()" || exit 1

CMD ["uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8085"]
