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

EXPOSE 8080

ENTRYPOINT ["python", "tools/run_knowledge_service.py", "--host", "0.0.0.0", "--port", "8080", "--runtime-dir", "/var/lib/knowledge"]
