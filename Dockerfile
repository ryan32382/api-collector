FROM python:3.9-alpine

WORKDIR /app

COPY api_collector.py .

RUN pip install --no-cache-dir psycopg2-binary requests

CMD ["python", "api_collector.py"]
