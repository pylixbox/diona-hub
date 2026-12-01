import unittest
from datetime import datetime
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import Alert


class TestConfig:
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    NODE_API_KEY = "test-node-key"
    NODE_STALE_MINUTES = 5
    TELEGRAM_BOT_TOKEN = ""
    TELEGRAM_CHAT_ID = ""
    TESTING = True


class AlertTimestampTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _post_alert(self, timestamp):
        return self.client.post(
            "/api/alerts",
            headers={"Authorization": "Bearer test-node-key"},
            json={
                "node_name": "sensor-test",
                "source_ip": "192.0.2.10",
                "target_ip": "192.0.2.20",
                "attack_type": "Controlled timestamp test",
                "timestamp": timestamp,
            },
        )

    def test_timezone_offset_is_normalized_to_utc_before_storage(self):
        with patch("app.routes.alerts.telegram.send_alert", return_value=True):
            response = self._post_alert("2026-12-02T00:02:37.676548+08:00")

        expected = datetime(2026, 12, 1, 16, 2, 37, 676548)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Alert.query.one().timestamp, expected)
        self.assertEqual(
            response.get_json()["timestamp"],
            "2026-12-01T16:02:37.676548",
        )

    def test_timezone_naive_timestamp_is_interpreted_as_utc(self):
        with patch("app.routes.alerts.telegram.send_alert", return_value=True):
            response = self._post_alert("2026-12-01T16:02:37.676548")

        expected = datetime(2026, 12, 1, 16, 2, 37, 676548)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Alert.query.one().timestamp, expected)

    def test_invalid_timestamp_is_rejected(self):
        with patch("app.routes.alerts.telegram.send_alert", return_value=True):
            response = self._post_alert("not-a-timestamp")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Alert.query.count(), 0)


if __name__ == "__main__":
    unittest.main()
