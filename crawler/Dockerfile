FROM docker.io/library/python:3.10-slim
WORKDIR /app
RUN --mount=type=bind,target=/src pip install --no-cache-dir -r /src/requirements.txt && \
    cp /src/*.py /app/
# Không cần EXPOSE port vì nó không mở API
CMD ["python", "crawler.py"]
