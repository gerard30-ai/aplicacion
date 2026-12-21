FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
# La veu local (Whisper) no s'instal·la al núvol: s'usa Azure Speech.
RUN grep -v -E "faster-whisper|^av" requirements.txt > r.txt && pip install --no-cache-dir -r r.txt
COPY server ./server
COPY web ./web
COPY scripts ./scripts
ENV DADES_DIR=/dades
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/healthz')"
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
