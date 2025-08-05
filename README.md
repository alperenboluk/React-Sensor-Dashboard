# 📡 Sensor Dashboard System

This is a **real-time sensor monitoring dashboard** built with **React + FastAPI + MQTT + SQL Server**, designed to visualize sensor data, detect outliers, and manage sensors dynamically through a complete full-stack architecture.

---

## 🚀 Features

### ✅ Frontend (React + Vite)
- 📊 Real-time sensor chart (line chart + outliers)
- 🧭 Dynamic sensor registration & deletion
- ⚙️ Min/max and outlier value configuration
- 🔁 Auto-refresh with custom interval (2s–5min)
- 🔍 Filtering: by date, value range, sampling rate
- 📦 Sidebar with sensor groupings
- 🌑 Light sensor stats: mean, standard deviation

### ✅ Backend (FastAPI)
- Sensor registration & deletion
- Sensor config updates (min/max + outlier rules)
- Sensor data ingestion and storage
- Outlier detection via rules or sliding window
- REST API for data & outliers
- Static config via `sensor_rules.json`, `config.json`

### ✅ Emulator Launcher
- Dynamically simulates sensors from `registered_sensors.json`
- Publishes values to MQTT broker with configurable delay & failure
- Start/stop each sensor individually

---

## 🧱 Architecture

```
+-------------+     +-------------------+     +--------------------+
| React Front | --> | FastAPI Analyzer  | --> | SQL Server         |
+-------------+     | /register /sensor |     | sensor_data, rules |
       |            +-------------------+     +--------------------+
       ↓
+-------------------+       +----------------------+
| Sidebar UI        |       | SensorChart + Stats |
| Register/Edit     |       | Graph + Outliers    |
+-------------------+       +----------------------+

           +-------------+       +----------------------+
           | MQTT Broker | <---> | Emulator Launcher     |
           +-------------+       +----------------------+
```

---

## 📂 Folder Structure (example)

```
sensor-dashboard/
├── frontend/
│   ├── App.jsx, Sidebar.jsx, SensorChart.jsx, ...
├── backend/
│   ├── data_analyzer.py
│   ├── data_collector.py
│   ├── emulator_launcher.py
├── data/
│   ├── registered_sensors.json
│   ├── sensor_rules.json
├── config.json
├── docker-compose.yml
└── README.md
```

---

## 🐳 Running with Docker Compose

```bash
git clone https://github.com/your-username/sensor-dashboard.git
cd sensor-dashboard
docker-compose up --build
```

### Ports
- Frontend: `http://localhost:5173` (optional if added)
- FastAPI backend: `http://localhost:5000/docs`
- Data Collector API: `http://localhost:7000`
- Emulator API: `http://localhost:8000`
- MQTT Broker: `localhost:1883`

---

## 🔧 Technologies Used

| Layer       | Technology                          |
|-------------|-------------------------------------|
| Frontend    | React, Chart.js, Axios, CSS         |
| Backend     | FastAPI, Pydantic, pymssql          |
| Messaging   | MQTT (Mosquitto)                    |
| Database    | Microsoft SQL Server                |
| Simulation  | Python Threads, MQTT, JSON config   |
| Container   | Docker, Docker Compose              |

---

## 🔮 Future Improvements

- InfluxDB or TimescaleDB support
- WebSocket integration for true real-time charts
- Authentication and role-based dashboards
- Export options (CSV, Excel)
- Unit & integration tests

---

## 🧪 Sample API Endpoints

| Method | Endpoint                           | Description                        |
|--------|------------------------------------|------------------------------------|
| GET    | `/sensor/{sensor}`                | Get sensor values (with filters)   |
| GET    | `/sensor/{sensor}/outlier`        | Get outlier values                 |
| POST   | `/register`                       | Register a new sensor              |
| POST   | `/delete`                         | Delete a sensor                    |
| PUT    | `/update`                         | Update sensor config               |
| GET    | `/sensors/full`                   | List all registered sensors        |
| POST   | `/enable`, `/disable`             | Enable/disable sensor (emulator)   |

---


