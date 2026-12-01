FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app/src HF_HOME=/cache/hf
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY eval ./eval
EXPOSE 8000
CMD ["uvicorn", "marketrag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
