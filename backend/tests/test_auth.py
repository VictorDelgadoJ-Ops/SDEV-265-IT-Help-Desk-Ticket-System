import unittest
from unittest.mock import MagicMock, patch

from werkzeug.security import check_password_hash, generate_password_hash

from backend.app import create_app


class AuthRoutesTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "DB_HOST": "localhost",
                "DB_PORT": 5433,
                "DB_NAME": "it_help_desk",
                "DB_USER": "helpdesk_app",
                "DB_PASSWORD": "test-password",
            }
        )
        self.client = self.app.test_client()

    def make_connection(self, rows):
        connection = MagicMock()
        cursor = MagicMock()
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = rows
        return connection, cursor

    @patch("backend.app.routes.auth._connect")
    def test_registration_creates_user_and_technician_accounts(self, connect):
        user_row = (17, "Taylor", "Example", "taylor@example.com", "Technician")
        connection, cursor = self.make_connection([(17,), user_row])
        connect.return_value = connection

        response = self.client.post(
            "/api/auth/register",
            json={
                "firstName": "Taylor",
                "lastName": "Example",
                "email": "Taylor@Example.com",
                "password": "secure-passphrase",
                "role": "Technician",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["user"]["role"], "Technician")
        self.assertEqual(response.json["user"]["email"], "taylor@example.com")
        self.assertEqual(cursor.execute.call_count, 2)
        insert_parameters = cursor.execute.call_args_list[0].args[1]
        self.assertEqual(insert_parameters[2], "taylor@example.com")
        self.assertTrue(check_password_hash(insert_parameters[3], "secure-passphrase"))

    @patch("backend.app.routes.auth._connect")
    def test_registration_does_not_allow_manager_role(self, connect):
        response = self.client.post(
            "/api/auth/register",
            json={
                "firstName": "Taylor",
                "lastName": "Example",
                "email": "taylor@example.com",
                "password": "secure-passphrase",
                "role": "Manager",
            },
        )

        self.assertEqual(response.status_code, 400)
        connect.assert_not_called()

    @patch("backend.app.routes.auth._connect")
    def test_login_starts_session_and_current_user_returns_account(self, connect):
        user_row = (17, "Taylor", "Example", "taylor@example.com", "User")
        login_row = user_row + (generate_password_hash("secure-passphrase"),)
        connection, cursor = self.make_connection([login_row, user_row])
        connect.return_value = connection

        response = self.client.post(
            "/api/auth/login",
            json={"email": "TAYLOR@example.com", "password": "secure-passphrase"},
        )
        current_user_response = self.client.get("/api/auth/me")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["user"]["id"], 17)
        self.assertEqual(current_user_response.status_code, 200)
        self.assertEqual(current_user_response.json["user"]["email"], "taylor@example.com")
        self.assertEqual(cursor.execute.call_args_list[0].args[1], ("taylor@example.com",))
        self.assertEqual(cursor.execute.call_args_list[1].args[1], (17,))

    @patch("backend.app.routes.auth._connect")
    def test_login_rejects_incorrect_password(self, connect):
        user_row = (17, "Taylor", "Example", "taylor@example.com", "User")
        connection, _cursor = self.make_connection(
            [user_row + (generate_password_hash("correct-password"),)]
        )
        connect.return_value = connection

        response = self.client.post(
            "/api/auth/login",
            json={"email": "taylor@example.com", "password": "incorrect-password"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json, {"error": "Email or password is incorrect."})


if __name__ == "__main__":
    unittest.main()
