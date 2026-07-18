FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code is mounted as a volume in docker-compose for hot reload during
# development; this COPY keeps the image self-contained for a standalone
# `docker build` / production run too.
COPY backend/ /app
COPY frontend/ /app/frontend

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
