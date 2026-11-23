import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from backend.app import create_app


class TicketRoutesTests(unittest.TestCase):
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

    def make_connection(self, user_row, tickets=None):
        connection = MagicMock()
        cursor = MagicMock()
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = user_row
        cursor.fetchall.return_value = tickets or []
        return connection, cursor

    def sign_in_as(self, user_id):
        with self.client.session_transaction() as browser_session:
            browser_session["user_id"] = user_id

    @patch("backend.app.routes.tickets._connect")
    def test_requester_sees_only_their_tickets(self, connect):
        self.sign_in_as(17)
        ticket = (
            54,
            "Laptop won't start",
            "The power light is off.",
            "Hardware",
            "Computer or laptop",
            "Open",
            "High",
            "Taylor Example",
            None,
            None,
            datetime(2026, 1, 2, tzinfo=timezone.utc),
            datetime(2026, 1, 2, tzinfo=timezone.utc),
        )
        _connection, cursor = self.make_connection((17, 1, "User"), [ticket])
        connect.return_value = _connection

        response = self.client.get("/api/tickets")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["tickets"][0]["id"], 54)
        self.assertIn('WHERE t."userID" = %s', cursor.execute.call_args_list[1].args[0])
        self.assertEqual(cursor.execute.call_args_list[1].args[1], (17,))

    @patch("backend.app.routes.tickets._connect")
    def test_create_ticket_rejects_an_invalid_priority(self, connect):
        response = self.client.post(
            "/api/tickets",
            json={
                "title": "Laptop issue",
                "description": "The laptop will not start.",
                "categoryId": 1,
                "priority": "Urgent",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"], "Choose a valid priority.")
        connect.assert_not_called()

    @patch("backend.app.routes.tickets._connect")
    def test_create_ticket_saves_selected_priority(self, connect):
        self.sign_in_as(17)
        connection, cursor = self.make_connection((17, 1, "User"))
        cursor.fetchone.side_effect = [
            (17, 1, "User"),
            (1,),
            (83,),
            (
                83,
                "Laptop issue",
                "The laptop will not start.",
                "Hardware",
                "Computer or laptop",
                "Open",
                "High",
                "Taylor Example",
                None,
                None,
                datetime(2026, 1, 2, tzinfo=timezone.utc),
                datetime(2026, 1, 2, tzinfo=timezone.utc),
            ),
        ]
        connect.return_value = connection

        response = self.client.post(
            "/api/tickets",
            json={
                "title": "Laptop issue",
                "description": "The laptop will not start.",
                "categoryId": 1,
                "subcategoryId": 2,
                "priority": "High",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["ticket"]["priority"], "High")
        self.assertIn('"priority"', cursor.execute.call_args_list[2].args[0])
        self.assertEqual(cursor.execute.call_args_list[2].args[1][-1], "High")

    @patch("backend.app.routes.tickets._connect")
    def test_technician_cannot_create_a_request_for_a_requester(self, connect):
        self.sign_in_as(23)
        connection, _cursor = self.make_connection((23, 2, "Technician"))
        connect.return_value = connection

        response = self.client.post(
            "/api/tickets",
            json={
                "title": "Printer issue",
                "description": "Printer is offline.",
                "categoryId": 1,
            },
        )

        self.assertEqual(response.status_code, 403)

    @patch("backend.app.routes.tickets._connect")
    def test_only_technicians_can_claim_tickets(self, connect):
        self.sign_in_as(17)
        connection, _cursor = self.make_connection((17, 1, "User"))
        connect.return_value = connection

        response = self.client.post("/api/tickets/54/claim")

        self.assertEqual(response.status_code, 403)

    @patch("backend.app.routes.tickets._connect")
    def test_ticket_list_requires_a_signed_in_user(self, connect):
        response = self.client.get("/api/tickets")

        self.assertEqual(response.status_code, 401)
        connect.assert_called_once()


if __name__ == "__main__":
    unittest.main()
