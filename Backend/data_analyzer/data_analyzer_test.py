import unittest
from data_analyzer.data_analyzer import app, is_outlier, insert_outlier
from fastapi.testclient import TestClient
from unittest.mock import patch , MagicMock

client = TestClient(app)

class TestDataAnalyzer(unittest.TestCase):
    def test_health_check(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text, '"200"')

    def test_analyze_data_invalid_sensor(self):
        response = client.post("/analyze", json={"sensor": "invalid", "value": 25.0, "timestamp": 1700000000.0})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid sensor type", response.text)
    
    @patch("data_analyzer.data_analyzer.get_sensor_values")
    def test_is_outlier(self , mock_values):
        self.assertFalse(is_outlier("humidity", 25.0))  # Assuming not enough data
    
    @patch("data_analyzer.data_analyzer.get_db_connection")
    def test_insert_outlier(self , mock_db):
        try:
            insert_outlier("humidity", 25.0, 1700000000.0)
        except Exception as e:
            self.fail(f"insert_outlier raised an exception: {e}")

if __name__ == "__main__":
    unittest.main()
