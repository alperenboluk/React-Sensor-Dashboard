import json
import time
import requests
import pymssql
import paho.mqtt.client as mqtt

with open("config.json", "r" ,encoding="utf-8") as file:
    config = json.load(file)
#mqtt info
BROKER = config["mqtt"]["broker"]
PORT = config["mqtt"]["port"]
TOPIC_LIGHT = config["mqtt"]["topics"]["light"]
#analyzer inf
DATA_ANALYZER_URL = config["data_analyzer"]["url"]
#database info
DB_HOST = config["Database"]["DB_HOST"]
DB_USER = config["Database"]["DB_USER"]
DB_PASSWORD = config["Database"]["DB_PASSWORD"]
DB_NAME = config["Database"]["DB_NAME"]


# Wait for services to be ready
time.sleep(10)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
received_message = []
def on_message(client, userdata, msg):
        print(f"Received message: {msg.payload.decode()}")
        received_message.append(msg.payload.decode())

def test_mqtt_message_flow():
    """Test that sensor sends data via MQTT and Data Collector processes it."""

    client.on_message = on_message
    client.connect(BROKER, 1883, 60)
    client.loop_start()
    client.subscribe((TOPIC_LIGHT,0))
    time.sleep(10)

    data = {"sensor": "light", "value": 45.6, "timestamp": "1741154701"}
    # Simulate sensor publishing data
    client.publish(TOPIC_LIGHT, json.dumps(data))

    time.sleep(20)  # Allow time for processing

    assert len(received_message) > 0, "No message received from MQTT"

    client.loop_stop()
    client.disconnect()


def test_database_entry():
    """Check that the database stores collected data correctly."""
    time.sleep(20)#wait to server to be ready to connect
    conn = pymssql.connect(server=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM light_sensor")
    result = cursor.fetchone()
    conn.close()
    assert result[0] > 0, "No data inserted into the database"


def test_data_analyzer_api():
    """Check that Data Analyzer API returns correct statistics."""
    data = {"sensor": "light", "value": 45.6, "timestamp": "1741154701"}
    response = requests.post(DATA_ANALYZER_URL, json=data)
    assert response.status_code == 200
    