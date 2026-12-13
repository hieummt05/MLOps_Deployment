FROM docker.io/library/python:3.10-slim

WORKDIR /app

RUN --mount=type=bind,target=/src pip install --no-cache-dir -r /src/requirements.txt && \
    cp /src/app.py /app/

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
