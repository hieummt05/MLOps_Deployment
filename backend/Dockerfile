FROM docker.io/library/python:3.10-slim
WORKDIR /app
RUN --mount=type=bind,target=/src pip install --no-cache-dir -r /src/requirements.txt && \
    cd /src && cp -R api clients core db repositories schemas services workers app.py manage_admin.py /app/
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
