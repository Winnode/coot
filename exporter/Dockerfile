FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY canton_exporter.py .

EXPOSE 9573

CMD ["python", "canton_exporter.py"]
