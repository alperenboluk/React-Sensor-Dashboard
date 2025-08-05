FROM python:3.12

WORKDIR /app

COPY data_analyzer.py /app


RUN apt-get update && apt-get install -y curl
# Install dependencies
RUN pip install fastapi uvicorn pymssql paho-mqtt==2.0.0 numpy

# Expose the port for REST API
EXPOSE 5000

# Run the Data Analyzer
CMD ["uvicorn", "data_analyzer:app", "--host", "0.0.0.0", "--port", "5000"]


