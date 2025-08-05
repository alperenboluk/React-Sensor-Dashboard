FROM python:3.12-slim

WORKDIR /app

COPY emulator_launcher.py .

EXPOSE 8000

RUN pip install --no-cache-dir fastapi uvicorn pymssql paho-mqtt==2.0.0 requests

CMD ["python", "emulator_launcher.py"]
