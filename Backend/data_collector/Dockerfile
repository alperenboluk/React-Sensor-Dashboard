FROM python:3.12

WORKDIR /app

COPY data_collector.py /app/

RUN pip install --no-cache-dir fastapi uvicorn pymssql paho-mqtt==2.0.0 requests

EXPOSE 7000

CMD ["python", "data_collector.py"]
