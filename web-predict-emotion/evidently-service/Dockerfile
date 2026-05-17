FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .

# Robust pip: timeout dài + retry nhiều, dùng mirror Tsinghua (nhanh ở VN)
# fallback sang PyPI gốc nếu mirror miss package.
RUN pip install --no-cache-dir \
        --default-timeout=300 \
        --retries 10 \
        --index-url https://pypi.tuna.tsinghua.edu.cn/simple/ \
        --extra-index-url https://pypi.org/simple/ \
        --trusted-host pypi.tuna.tsinghua.edu.cn \
        -r requirements.txt

COPY service.py .

EXPOSE 8085
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8085/health').read()" || exit 1

CMD ["uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8085"]
