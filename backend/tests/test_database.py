import unittest
from unittest.mock import patch

from backend.app.database import connect_database


class DatabaseConnectionTests(unittest.TestCase):
    @patch("backend.app.database.psycopg.connect")
    def test_uses_database_url_when_configured(self, connect):
        config = {
            "DATABASE_URL": "postgres://db-user:secret@db.example.com:5432/helpdesk",
            "DB_HOST": "localhost",
            "DB_PORT": 5433,
            "DB_NAME": "local_helpdesk",
            "DB_USER": "local_user",
            "DB_PASSWORD": "local_password",
        }

        connect_database(config)

        connect.assert_called_once_with(
            config["DATABASE_URL"],
            connect_timeout=3,
        )

    @patch("backend.app.database.psycopg.connect")
    def test_uses_local_connection_settings_without_database_url(self, connect):
        config = {
            "DATABASE_URL": None,
            "DB_HOST": "localhost",
            "DB_PORT": 5433,
            "DB_NAME": "local_helpdesk",
            "DB_USER": "local_user",
            "DB_PASSWORD": "local_password",
        }

        connect_database(config)

        connect.assert_called_once_with(
            host="localhost",
            port=5433,
            dbname="local_helpdesk",
            user="local_user",
            password="local_password",
            connect_timeout=3,
        )


if __name__ == "__main__":
    unittest.main()
