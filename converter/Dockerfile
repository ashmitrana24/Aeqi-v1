# Turns an uploaded Word file into a PDF. Runs with no internet access and a read-only
# disk (see docker-compose.yml), because it opens files that strangers wrote.
FROM python:3.11-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libreoffice-writer-nogui \
        fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea fonts-noto-core && \
    rm -rf /var/lib/apt/lists/* && \
    useradd --system --uid 10001 converter

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY server.py /srv/server.py
USER converter
EXPOSE 8100
CMD ["python", "/srv/server.py"]
