FROM python:3.12-slim

WORKDIR /app

COPY requirements-knowledge.txt /app/requirements-knowledge.txt
RUN pip install --no-cache-dir -r /app/requirements-knowledge.txt

COPY . /app

ENV PYTHONUNBUFFERED=1
ENV KNOWLEDGE_RUNTIME_DIR=/var/lib/knowledge
ENV KNOWLEDGE_SERVICE_TOKEN=
ENV GOOGLE_DRIVE_ACCESS_TOKEN=
ENV GOOGLE_DRIVE_SOURCE_FOLDER_ID=
ENV KNOWLEDGE_AUDIT_LOG=/var/lib/knowledge/audit.jsonl
ENV KNOWLEDGE_DENSE_READ_ONLY=true

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 CMD python -c "import json,urllib.request; data=json.load(urllib.request.urlopen('http://127.0.0.1:8080/v1/knowledge/health', timeout=3)); raise SystemExit(0 if data.get('ready') else 1)"

EXPOSE 8080

ENTRYPOINT ["python", "tools/run_knowledge_service.py", "--host", "0.0.0.0", "--port", "8080", "--runtime-dir", "/var/lib/knowledge"]
