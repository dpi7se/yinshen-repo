# 隐神软仓 - 多阶段构建
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime
# 拷贝已安装的 Python 包
COPY --from=builder /root/.local /home/yinshen/.local
WORKDIR /app
COPY app/ ./app/
COPY requirements.txt .

# 创建非 root 用户
RUN groupadd -r yinshen && useradd -r -g yinshen -d /app -s /sbin/nologin yinshen \
    && mkdir -p /data && chown -R yinshen:yinshen /app /data

USER yinshen

ENV PATH=/home/yinshen/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATA_DIR=/data

EXPOSE 8000
VOLUME ["/data"]

# 健康检查
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz').read()" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
