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

COPY crawler.py .

ENTRYPOINT ["python", "crawler.py"]
