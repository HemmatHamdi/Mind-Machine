FROM python:3.11-slim
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY frontend/ /app/frontend/
CMD ["sh", "-c", "exec python -m uvicorn main:app --host 0.0.0.0 --port \"$PORT\""]
