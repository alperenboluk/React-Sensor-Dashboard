import statistics
import json
from datetime import datetime,timedelta
from collections import deque
import os
import pymssql
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from fastapi import Query
# Config
CONFIG_FILE = "config.json"
SENSOR_FILE = "registered_sensors.json"
RULES_FILE = "sensor_rules.json"

with open(CONFIG_FILE, "r", encoding="utf-8") as file:
    config = json.load(file)

DB_HOST = config["Database"]["DB_HOST"]
DB_USER = config["Database"]["DB_USER"]
DB_PASSWORD = config["Database"]["DB_PASSWORD"]
DB_NAME = config["Database"]["DB_NAME"]

WINDOW_SIZE = 10
light_window = deque(maxlen=WINDOW_SIZE)

# DB bağlantısı
def get_db_connection():
    return pymssql.connect(
        server=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )

# FastAPI uygulaması
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return "200 OK"

# Sensor kaydı
class SensorRegisterRequest(BaseModel):
    sensor_type: str
    sensor_name: str
    min_value: float = None
    max_value: float = None
    outlier_min: Optional[float] = None
    outlier_max: Optional[float] = None
    

@app.post("/register")
def register_sensor(req: SensorRegisterRequest):
    sensor_type = req.sensor_type.lower()
    sensor_name = req.sensor_name.lower()

    with open(CONFIG_FILE, "r+", encoding="utf-8") as f:
        config = json.load(f)
        sensor_config = config["sensors"]

        if sensor_type not in sensor_config:
            if sensor_type not in sensor_config:
                if req.min_value is None or req.max_value is None:
                    raise HTTPException(status_code=400, detail="new_type")


            sensor_config[sensor_type] = {
                "sampling_rate": 2,
                "failure_probability": 0.05,
                "min_value": req.min_value,
                "max_value": req.max_value
            }
            f.seek(0)
            json.dump(config, f, indent=2)
            f.truncate()

            if os.path.exists(RULES_FILE):
                with open(RULES_FILE, "r", encoding="utf-8") as rf:
                    rules = json.load(rf)
            else:
                rules = {}

            rules[sensor_type] = {
                "outlier_min": req.outlier_min if req.outlier_min is not None else "",
                "outlier_max": req.outlier_max if req.outlier_max is not None else "",
}

            with open(RULES_FILE, "w", encoding="utf-8") as rf:
                json.dump(rules, rf, indent=2)

    if os.path.exists(SENSOR_FILE):
        with open(SENSOR_FILE, "r", encoding="utf-8") as f:
            sensors = json.load(f)
    else:
        sensors = {}

    existing_ids = [sid for sid in sensors if sid.startswith(sensor_type + "-")]
    max_index = max([int(s.split("-")[1]) for s in existing_ids], default=0)
    new_id = f"{sensor_type}-{max_index + 1}"

    sensors[new_id] = {
        "type": sensor_type, 
        "name": sensor_name,
        "enabled": False}
    with open(SENSOR_FILE, "w", encoding="utf-8") as f:
        json.dump(sensors, f, indent=2)

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sensors (sensor_id, sensor_type, sensor_name) VALUES (%s, %s, %s)",
            (new_id, sensor_type, sensor_name)
        )
        conn.commit()
    except Exception as e:
        print("❌ DB insert error:", e)
    finally:
        conn.close()


    return {"sensor_id": new_id}

# Sensor silme
class SensorDeleteRequest(BaseModel):
    sensor: str

@app.post("/delete")
def delete_sensor(req: SensorDeleteRequest):
    sensor_id = req.sensor.strip().lower()
    sensor_type = sensor_id.split("-")[0]

    # registered_sensors.json'dan oku
    if os.path.exists(SENSOR_FILE):
        with open(SENSOR_FILE, "r", encoding="utf-8") as f:
            sensors = json.load(f)
    else:
        sensors = {}

    if sensor_id not in sensors:
        raise HTTPException(status_code=404, detail="Sensor not found")

    # Sil
    sensors.pop(sensor_id, None)

    # Kaydet
    with open(SENSOR_FILE, "w", encoding="utf-8") as f:
        json.dump(sensors, f, indent=2)

    # Database'ten sil
    # Database'ten sil
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

    # Önce outliers tablosundan sil
        cursor.execute("DELETE FROM outliers WHERE sensor_id = %s", (sensor_id,))

    # Ardından sensor_data tablosundan sil
        cursor.execute("DELETE FROM sensor_data WHERE sensor_id = %s", (sensor_id,))

    # En son sensors tablosundan sil
        cursor.execute("DELETE FROM sensors WHERE sensor_id = %s", (sensor_id,))

        conn.commit()
        conn.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SQL error: {e}")


    # Geriye kalan sensör tiplerini kontrol et
    remaining_types = [
        s["type"] for sid, s in sensors.items()
        if sid != sensor_id
    ]

    if sensor_type not in remaining_types:
        # config.json'dan sil
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r+", encoding="utf-8") as f:
                config = json.load(f)
                if sensor_type in config.get("sensors", {}):
                    del config["sensors"][sensor_type]
                    f.seek(0)
                    json.dump(config, f, indent=2)
                    f.truncate()

        # sensor_rules.json'dan sil
        if os.path.exists(RULES_FILE):
            with open(RULES_FILE, "r+", encoding="utf-8") as rf:
                rules = json.load(rf)
                if sensor_type in rules:
                    del rules[sensor_type]
                    rf.seek(0)
                    json.dump(rules, rf, indent=2)
                    rf.truncate()

    return {"deleted": sensor_id}

@app.get("/config")
def get_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config
    else:
        raise HTTPException(status_code=404, detail="config.json not found")


@app.get("/rules")
def get_rules():
    if os.path.exists(RULES_FILE):
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            rules = json.load(f)
        return rules
    else:
        raise HTTPException(status_code=404, detail="sensor_rules.json not found")


@app.put("/update")
def update_sensor_config(data: dict):
    sensor_id = data.get("sensor_id")
    sensor_type = sensor_id.split("-")[0] if sensor_id else None

    if not sensor_type:
        raise HTTPException(status_code=400, detail="Invalid sensor_id")

    # Update config.json
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r+", encoding="utf-8") as f:
            config = json.load(f)
            if sensor_type in config.get("sensors", {}):
                config["sensors"][sensor_type]["min_value"] = data.get("min_value")
                config["sensors"][sensor_type]["max_value"] = data.get("max_value")
                f.seek(0)
                json.dump(config, f, indent=2)
                f.truncate()
    else:
        raise HTTPException(status_code=404, detail="config.json not found")

    # Update sensor_rules.json
    if os.path.exists(RULES_FILE):
        with open(RULES_FILE, "r+", encoding="utf-8") as f:
            rules = json.load(f)
            if sensor_type in rules:
                rules[sensor_type]["outlier_min"] = data.get("outlier_min")
                rules[sensor_type]["outlier_max"] = data.get("outlier_max")
                f.seek(0)
                json.dump(rules, f, indent=2)
                f.truncate()
    else:
        raise HTTPException(status_code=404, detail="sensor_rules.json not found")

    return {"status": "updated", "sensor_id": sensor_id}






# Sensor verisi alma
@app.get("/sensor/{sensor}")
def get_sensor_data(
    sensor: str,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    min: Optional[float] = Query(None),
    max: Optional[float] = Query(None),
    interval: Optional[int] = Query(None)   # sampling parametre ama bucket yok!
):
    where_clauses = ["sensor_id = %s"]
    params = [sensor]

    if start:
        where_clauses.append("timestamp >= %s")
        params.append(start)
    if end:
        where_clauses.append("timestamp <= %s")
        params.append(end)
    if min is not None:
        where_clauses.append("value >= %s")
        params.append(min)
    if max is not None:
        where_clauses.append("value <= %s")
        params.append(max)

    where_sql = " AND ".join(where_clauses)

    if start or end or min is not None or max is not None:
        query = f"""
            SELECT * FROM sensor_data
            WHERE {where_sql}
            ORDER BY timestamp ASC
        """
    else:
        query = f"""
            SELECT TOP 25 * FROM sensor_data
            WHERE {where_sql}
            ORDER BY timestamp DESC
        """

    try:
        conn = get_db_connection()
        cursor = conn.cursor(as_dict=True)
        cursor.execute(query, tuple(params))
        data = cursor.fetchall()
        conn.close()

        # ✅ Sampling: Python tarafında interval uygula
        if interval and data:
            sampled = []
            next_time = data[0]['timestamp']
            for row in data:
                if row['timestamp'] >= next_time:
                    sampled.append(row)
                    next_time = row['timestamp'] + timedelta(seconds=interval)
            data = sampled

        return {"sensor_id": sensor, "last_25_data": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




# Outlier verisi alma
@app.get("/sensor/{sensor}/outlier")
def get_sensor_outliers(
    sensor: str,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    min: Optional[float] = Query(None),
    max: Optional[float] = Query(None),
):
    where_clauses = ["o.sensor_id = %s"]
    params = [sensor]

    if start:
        where_clauses.append("d.timestamp >= %s")
        params.append(start)
    if end:
        where_clauses.append("d.timestamp <= %s")
        params.append(end)
    if min is not None:
        where_clauses.append("o.value >= %s")
        params.append(min)
    if max is not None:
        where_clauses.append("o.value <= %s")
        params.append(max)

    where_sql = " AND ".join(where_clauses)

    if start or end or min is not None or max is not None:
        query = f"""
            SELECT o.id, o.sensor_id, o.value, d.timestamp
            FROM outliers o
            LEFT JOIN sensor_data d ON o.source_data_id = d.id
            WHERE {where_sql}
            ORDER BY d.timestamp ASC
        """
    else:
        query = f"""
            SELECT TOP 25 o.id, o.sensor_id, o.value, d.timestamp
            FROM outliers o
            LEFT JOIN sensor_data d ON o.source_data_id = d.id
            WHERE {where_sql}
            ORDER BY d.timestamp DESC
        """

    try:
        conn = get_db_connection()
        cursor = conn.cursor(as_dict=True)
        cursor.execute(query, tuple(params))
        data = cursor.fetchall()
        conn.close()
        return {"sensor_id": sensor, "last_25_outliers": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))






# Sensör listeleme
@app.get("/sensors")
def list_all_sensor_ids():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT sensor_id FROM sensors")
        sensor_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        return {"sensor_ids": sensor_ids}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sensors/full")
def get_full_sensor_list():
    try:
        if os.path.exists(SENSOR_FILE):
            with open(SENSOR_FILE, "r", encoding="utf-8") as f:
                sensors = json.load(f)
            return sensors
        else:
            return {}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Veri kayıt fonksiyonları
class SensorData(BaseModel):
    sensor: str
    value: float
    timestamp: float

def insert_sensor_data(sensor_id: str, value: float):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sensor_data (sensor_id, value) VALUES (%s, %s)",
        (sensor_id, value)
    )
    conn.commit()
    conn.close()

def insert_outlier(sensor_id: str, value: float):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT TOP 1 id FROM sensor_data WHERE sensor_id=%s ORDER BY timestamp DESC",
        (sensor_id,)
    )
    row = cursor.fetchone()
    source_data_id = row[0] if row else None

    if source_data_id:
        cursor.execute(
            "INSERT INTO outliers (sensor_id, value, source_data_id) VALUES (%s, %s, %s)",
            (sensor_id, value, source_data_id)
        )
    else:
        cursor.execute(
            "INSERT INTO outliers (sensor_id, value) VALUES (%s, %s)",
            (sensor_id, value)
        )
    conn.commit()
    conn.close()

# Outlier tespiti
def is_outlier(sensor: str, value: float):
    sensor_type = sensor.split("-")[0]

    if sensor_type == "light":
        light_window.append(value)
        if len(light_window) < WINDOW_SIZE:
            return False
        mean = statistics.mean(light_window)
        std_dev = statistics.stdev(light_window)
        return abs(value - mean) > 1.5 * std_dev

    if os.path.exists(RULES_FILE):
        with open(RULES_FILE, "r", encoding="utf-8") as rf:
            rules = json.load(rf)
        rule = rules.get(sensor_type)
        if rule:
            out_min = rule.get("outlier_min")
            out_max = rule.get("outlier_max")
            if out_min is not None and value < out_min:
                return True
            if out_max is not None and value > out_max:
                return True

    return False


# Analiz endpointi
@app.post("/analyze")
async def analyze_data(data: SensorData):
    insert_sensor_data(data.sensor, data.value)

    if is_outlier(data.sensor, data.value):
        insert_outlier(data.sensor, data.value)
        return {"status": "ok", "outlier": True}

    return {"status": "ok", "outlier": False}