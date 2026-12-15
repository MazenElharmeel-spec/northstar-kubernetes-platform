FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d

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
