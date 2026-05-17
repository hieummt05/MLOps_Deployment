FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir \
        --default-timeout=300 \
        --retries 10 \
        --index-url https://pypi.tuna.tsinghua.edu.cn/simple/ \
        --extra-index-url https://pypi.org/simple/ \
        --trusted-host pypi.tuna.tsinghua.edu.cn \
        -r requirements.txt

COPY main.py .

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
