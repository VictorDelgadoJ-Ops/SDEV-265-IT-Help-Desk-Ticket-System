import unittest
from unittest.mock import MagicMock, patch

import psycopg

from backend.app import create_app


class HealthRoutesTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "DB_HOST": "localhost",
                "DB_PORT": 5433,
                "DB_NAME": "it_help_desk",
                "DB_USER": "helpdesk_app",
                "DB_PASSWORD": "test-password",
            }
        )
        self.client = self.app.test_client()

    def test_application_health(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

    @patch("backend.app.routes.health.psycopg.connect")
    def test_database_health_when_connected(self, connect):
        connection = MagicMock()
        cursor = MagicMock()
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        connect.return_value = connection

        response = self.client.get("/api/health/database")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok", "database": "connected"})
        connect.assert_called_once_with(
            host="localhost",
            port=5433,
            dbname="it_help_desk",
            user="helpdesk_app",
            password="test-password",
            connect_timeout=3,
        )
        cursor.execute.assert_called_once_with("SELECT 1")

    @patch("backend.app.routes.health.psycopg.connect", side_effect=psycopg.OperationalError("unavailable"))
    def test_database_health_when_connection_fails(self, _connect):
        response = self.client.get("/api/health/database")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {"status": "error", "database": "unavailable"})


if __name__ == "__main__":
    unittest.main()
