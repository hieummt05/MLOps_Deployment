FROM docker.io/library/python:3.10-slim
WORKDIR /app
RUN --mount=type=bind,target=/src pip install --no-cache-dir -r /src/requirements.txt && \
    cd /src && cp -R api clients core db repositories schemas services workers app.py manage_admin.py /app/
# The CI checkout uses umask 077. Only the isolated router runs as UID 10001.
RUN chmod 755 /app/services && chmod 644 /app/services/__init__.py /app/services/bulk_router.py
USER 10001
RUN python -c "import services.bulk_router"
USER 0
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
