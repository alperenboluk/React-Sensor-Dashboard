import unittest
from data_collector.data_collector import store_sensor_data, send_to_analyzer, on_message
from unittest.mock import patch, MagicMock
import json


class TestDataCollector(unittest.TestCase):
    @patch("data_collector.data_collector.get_db_connection")
    def test_store_sensor_data(self, mock_db):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_db.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        
        store_sensor_data("light", 50.0, "2025-02-17 12:00:00")
        mock_cursor.execute.assert_called()
        mock_conn.commit.assert_called()
        
    @patch("data_collector.data_collector.requests.post")
    def test_send_to_analyzer(self, mock_post):
        data = {"sensor": "light", "value": 50.0, "timestamp": 1700000000.0}
        send_to_analyzer(data)
        mock_post.assert_called()

    @patch("data_collector.data_collector.store_sensor_data")
    @patch("data_collector.data_collector.send_to_analyzer")
    def test_on_message(self, mock_send, mock_store):
        mock_msg = MagicMock()
        mock_msg.payload.decode.return_value = json.dumps({"sensor": "humidity", "value": 45.0, "timestamp": 1700000000.0})
        on_message(None,None, mock_msg)
        mock_store.assert_called()
        mock_send.assert_called()

if __name__ == "__main__":
    unittest.main()
