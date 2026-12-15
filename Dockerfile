FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --chown=10001:10001 app/server.py /app/server.py
LABEL org.opencontainers.image.title="Northstar Kubernetes Platform" \
      org.opencontainers.image.description="Instrumented stateless service for Kubernetes progressive-delivery examples" \
      org.opencontainers.image.licenses="MIT"
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["python", "/app/server.py"]
