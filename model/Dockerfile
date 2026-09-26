FROM localhost:30080/mlops/sentiment-base:latest

WORKDIR /app

# Enforce the transformers version the VIP DistilBERT was logged with. The base
# image may have been built with an unpinned (5.x) transformers that removed
# DistilBertSdpaAttention, breaking VIP load. This is a no-op once the base
# image is rebuilt from the pinned model/Dockerfile.base.
RUN pip install --no-cache-dir transformers==4.57.6

# Vì thư viện đã có sẵn trong Base Image, ta chỉ cần copy code
COPY . .

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
