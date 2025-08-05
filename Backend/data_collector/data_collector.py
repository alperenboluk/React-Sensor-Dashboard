import json
from datetime import datetime
import time
import requests
import threading
import paho.mqtt.client as mqtt
import pymssql
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pydantic import BaseModel
import os

# === FastAPI ===
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CONFIG_FILE = "config.json"
SENSOR_FILE = "registered_sensors.json"

with open(CONFIG_FILE, "r", encoding="utf-8") as file:
    config = json.load(file)

BROKER = config["mqtt"]["broker"]
PORT = config["mqtt"]["port"]
DATA_ANALYZER_URL = config["data_analyzer"]["url"]

DB_HOST = config["Database"]["DB_HOST"]
DB_USER = config["Database"]["DB_USER"]
DB_PASSWORD = config["Database"]["DB_PASSWORD"]
DB_NAME = config["Database"]["DB_NAME"]

ENABLED_SENSORS = set()  # başlangıçta hiçbiri yok
SUBSCRIBED_TOPICS = set()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

def get_db_connection():
    return pymssql.connect(
        server=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME
    )

def store_sensor_data(sensor_id, value, timestamp_str):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO sensor_data (sensor_id, value, timestamp) VALUES (%s, %s, %s)", (sensor_id, value, timestamp_str))
        conn.commit()
    except Exception as e:
        print(f"DB error: {e}")
    finally:
        cursor.close()
        conn.close()

def send_to_analyzer(data):
    try:
        response = requests.post(DATA_ANALYZER_URL, json=data, timeout=20)
        if response.status_code != 200:
            print(f"Analyzer HTTP {response.status_code}: {response.text}")
    except Exception as e:
        print(f"Analyzer error: {e}")

def update_subscriptions():
    global SUBSCRIBED_TOPICS

    desired_topics = {f"sensor/+/+"}  # Tüm sensör türlerini dinle

    for topic in SUBSCRIBED_TOPICS - desired_topics:
        print(f"🔻 Unsubscribed: {topic}")
        client.unsubscribe(topic)

    for topic in desired_topics - SUBSCRIBED_TOPICS:
        print(f"🔺 Subscribed: {topic}")
        client.subscribe(topic)

    SUBSCRIBED_TOPICS = desired_topics

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        sensor_id = payload.get('sensor')
        value = payload.get('value')
        ts = time.time()
        timestamp_str = datetime.fromtimestamp(ts).isoformat(sep=' ')

        if not sensor_id or value is None:
            print("Invalid payload:", payload)
            return

        if sensor_id not in ENABLED_SENSORS:
            return  # sadece enable edilenler işlenir

        payload['timestamp'] = ts
        send_to_analyzer(payload)

    except Exception as e:
        print(f"Message error: {e}")

class SensorControlRequest(BaseModel):
    sensor: str

@app.post("/enable")
async def enable_sensor(data: SensorControlRequest):
    sensor_id = data.sensor

    # ✅ Sensör kayıtlı mı kontrol et
    if os.path.exists(SENSOR_FILE):
        with open(SENSOR_FILE, "r", encoding="utf-8") as f:
            registered_sensors = json.load(f)
        if sensor_id not in registered_sensors:
            print(f"❌ Sensor '{sensor_id}' not found in registered_sensors.json.")
            raise HTTPException(status_code=404, detail=f"Sensor '{sensor_id}' not found")
    else:
        raise HTTPException(status_code=500, detail="registered_sensors.json not found")

    ENABLED_SENSORS.add(sensor_id)
    update_subscriptions()

    # ✅ Emulator başlat
    try:
        emulator_url = "http://emulator-launcher:8000/enable"
        res = requests.post(emulator_url, json={"sensor": sensor_id})
        if res.status_code != 200:
            print(f"Emulator start failed: {res.text}")
    except Exception as e:
        print(f"Emulator HTTP error: {e}")

    return {"enabled": list(ENABLED_SENSORS)}


@app.post("/disable")
async def disable_sensor(data: SensorControlRequest):
    sensor_id = data.sensor

    # ✅ Sensör kayıtlı mı kontrol et
    if os.path.exists(SENSOR_FILE):
        with open(SENSOR_FILE, "r", encoding="utf-8") as f:
            registered_sensors = json.load(f)
        if sensor_id not in registered_sensors:
            print(f"❌ Sensor '{sensor_id}' not found in registered_sensors.json.")
            raise HTTPException(status_code=404, detail=f"Sensor '{sensor_id}' not found")
    else:
        raise HTTPException(status_code=500, detail="registered_sensors.json not found")

    try:
        emulator_url = "http://emulator-launcher:8000/disable"
        res = requests.post(emulator_url, json={"sensor": sensor_id})
        if res.status_code != 200:
            print(f"Emulator disable failed: {res.text}")
    except Exception as e:
        print(f"Emulator HTTP error: {e}")

    ENABLED_SENSORS.discard(sensor_id)
    update_subscriptions()

    # Tüm kayıtlı sensörleri tekrar oku (disable listesi için)
    all_sensors = set(registered_sensors.keys())
    disabled_sensors = sorted(list(all_sensors - ENABLED_SENSORS))

    return {
        "disabled": disabled_sensors
    }


def run_api():
    uvicorn.run(app, host="0.0.0.0", port=7000)

if __name__ == "__main__":
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    threading.Thread(target=run_api, daemon=True).start()
    print("📡 MQTT + FastAPI ready at 7000 (no sensors enabled at startup)")

    while True:
        time.sleep(10)
