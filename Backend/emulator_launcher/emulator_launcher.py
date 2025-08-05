import json
import time
import random
import threading
import os
import paho.mqtt.client as mqtt
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

CONFIG_FILE = "config.json"
SENSORS_FILE = "registered_sensors.json"

with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    config = json.load(f)

BROKER = config["mqtt"]["broker"]
PORT = config["mqtt"]["port"]

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(BROKER, PORT, 60)
client.loop_start()

# sensor_id -> {"thread": Thread, "stop": Event}
running_sensors = {}

# FastAPI app
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SensorRequest(BaseModel):
    sensor: str

def generate_value(sensor_type):
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
        sensor_info = config["sensors"].get(sensor_type)
        if sensor_info:
            min_val = sensor_info.get("min_value", 0)
            max_val = sensor_info.get("max_value", 100)
            return round(random.uniform(min_val, max_val), 2)
    except Exception as e:
        print(f"generate_value error for {sensor_type}: {e}")
    return 0

def start_sensor(sensor_id, sensor_type):
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
        sensor_config = config["sensors"].get(sensor_type)

        if not sensor_config:
            raise ValueError(f"{sensor_type} not found in config.json")

        sampling_rate = sensor_config["sampling_rate"]
        failure_prob = sensor_config["failure_probability"]

        topic = f"sensor/{sensor_type}/{sensor_id}"
        stop_event = threading.Event()

        print(f"🚀 Başlatılıyor: {sensor_id} -> topic: {topic}, rate: {sampling_rate}, fail: {failure_prob}")

        def publish_loop():
            while not stop_event.is_set():
                try:
                    if random.random() >= failure_prob:
                        data = {
                            "sensor": sensor_id,
                            "value": generate_value(sensor_type),
                            "timestamp": time.time()
                        }
                        print(f"📡 {sensor_id} -> {data}")
                        client.publish(topic, json.dumps(data))
                except Exception as e:
                    print(f"❌ Publish error ({sensor_id}): {e}")
                time.sleep(sampling_rate)

        thread = threading.Thread(target=publish_loop, daemon=True)
        thread.start()
        running_sensors[sensor_id] = {"thread": thread, "stop": stop_event}

    except Exception as e:
        print(f"❌ start_sensor() exception for {sensor_id}: {e}")

def sensor_watcher_loop():
    known_sensors = set()
    while True:
        try:
            if os.path.exists(SENSORS_FILE):
                with open(SENSORS_FILE, "r", encoding="utf-8") as f:
                    sensors = json.load(f)
                current_sensors = set(sensors.keys())

                # Yeni eklenen sensörleri başlat
                for sensor_id in current_sensors:
                    info = sensors[sensor_id]
                    if info.get("enabled"):
                        if sensor_id not in running_sensors:
                            print(f"✅ Başlatılıyor (enabled): {sensor_id}")
                            start_sensor(sensor_id, info["type"])
                    else:
                        if sensor_id in running_sensors:
                            print(f"🛑 Durduruluyor (disabled): {sensor_id}")
                            running_sensors[sensor_id]["stop"].set()
                            del running_sensors[sensor_id]
        except Exception as e:
            print(f"❌ Sensor watch hatası: {e}")
        time.sleep(2)

@app.post("/enable")
def enable_sensor(req: SensorRequest):
    sensor_id = req.sensor

    if not os.path.exists(SENSORS_FILE):
        raise HTTPException(status_code=500, detail="registered_sensors.json not found")

    with open(SENSORS_FILE, "r+", encoding="utf-8") as f:
        sensors = json.load(f)
        if sensor_id not in sensors:
            raise HTTPException(status_code=404, detail="Sensor not found")

        sensors[sensor_id]["enabled"] = True  # ✅ FLAG TRUE
        f.seek(0)
        json.dump(sensors, f, indent=2)
        f.truncate()

    return {"message": f"{sensor_id} enabled"}



@app.post("/disable")
def disable_sensor(req: SensorRequest):
    sensor_id = req.sensor

    if not os.path.exists(SENSORS_FILE):
        raise HTTPException(status_code=500, detail="registered_sensors.json not found")

    with open(SENSORS_FILE, "r+", encoding="utf-8") as f:
        sensors = json.load(f)
        if sensor_id not in sensors:
            raise HTTPException(status_code=404, detail="Sensor not found")

        sensors[sensor_id]["enabled"] = False  # ✅ FLAG FALSE
        f.seek(0)
        json.dump(sensors, f, indent=2)
        f.truncate()

    return {"message": f"{sensor_id} disabled"}


if __name__ == "__main__":
    print("🟢 Emulator Launcher started...")
    threading.Thread(target=sensor_watcher_loop, daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=8000)
