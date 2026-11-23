import unittest
from datetime import datetime, timezone
from decimal import Decimal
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
    def test_requester_can_read_comments_on_their_ticket(self, connect):
        self.sign_in_as(17)
        connection, cursor = self.make_connection((17, 1, "User"))
        cursor.fetchone.side_effect = [(17, 1, "User"), (17, None, "Open")]
        cursor.fetchall.return_value = [
            (
                7,
                17,
                "Taylor",
                "Example",
                "User",
                "I tried restarting the laptop.",
                datetime(2026, 1, 2, tzinfo=timezone.utc),
            )
        ]
        connect.return_value = connection

        response = self.client.get("/api/tickets/54/comments")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["comments"][0]["text"], "I tried restarting the laptop.")
        self.assertEqual(response.json["comments"][0]["author"], "Taylor Example")

    @patch("backend.app.routes.tickets._connect")
    def test_requester_cannot_read_another_users_comments(self, connect):
        self.sign_in_as(17)
        connection, cursor = self.make_connection((17, 1, "User"))
        cursor.fetchone.side_effect = [(17, 1, "User"), (99, None, "Open")]
        connect.return_value = connection

        response = self.client.get("/api/tickets/54/comments")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(cursor.execute.call_count, 2)

    @patch("backend.app.routes.tickets._connect")
    def test_manager_ticket_filters_are_parameterized_and_composable(self, connect):
        self.sign_in_as(51)
        connection, cursor = self.make_connection((51, 3, "Manager"))
        connect.return_value = connection

        response = self.client.get(
            "/api/tickets?search=wifi&status=Open&priority=High"
            "&category=Network&assignee=unassigned"
        )

        query, parameters = cursor.execute.call_args_list[1].args
        self.assertEqual(response.status_code, 200)
        self.assertIn('t."title" ILIKE %s OR t."description" ILIKE %s', query)
        self.assertIn('ts."statusName" = %s', query)
        self.assertIn('t."priority" = %s', query)
        self.assertIn('c."categoryName" = %s', query)
        self.assertIn('t."assignedTo" IS NULL', query)
        self.assertNotIn("wifi", query)
        self.assertEqual(parameters, ("%wifi%", "%wifi%", "Open", "High", "Network"))

    @patch("backend.app.routes.tickets._connect")
    def test_ticket_list_rejects_an_invalid_priority_filter(self, connect):
        self.sign_in_as(51)
        connection, cursor = self.make_connection((51, 3, "Manager"))
        connect.return_value = connection

        response = self.client.get("/api/tickets?priority=Urgent")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"], "Choose a valid priority.")
        self.assertEqual(cursor.execute.call_count, 1)

    @patch("backend.app.routes.tickets._connect")
    def test_requester_cannot_filter_by_assignee(self, connect):
        self.sign_in_as(17)
        connection, cursor = self.make_connection((17, 1, "User"))
        connect.return_value = connection

        response = self.client.get("/api/tickets?assignee=unassigned")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(cursor.execute.call_count, 1)

    @patch("backend.app.routes.tickets._connect")
    def test_manager_can_view_ticket_metrics(self, connect):
        self.sign_in_as(51)
        connection, cursor = self.make_connection((51, 3, "Manager"))
        cursor.fetchone.side_effect = [(51, 3, "Manager"), (12, 4, 3, 2, 3, 5, Decimal("6.25"))]
        cursor.fetchall.side_effect = [
            [("High", 4), ("Medium", 6), ("Low", 2)],
            [("Network", 5), ("Hardware", 4), ("Software", 3)],
        ]
        connect.return_value = connection

        response = self.client.get("/api/tickets/metrics")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 12)
        self.assertEqual(response.json["open"], 4)
        self.assertEqual(response.json["inProgress"], 3)
        self.assertEqual(response.json["waiting"], 2)
        self.assertEqual(response.json["resolved"], 3)
        self.assertEqual(response.json["unassigned"], 5)
        self.assertEqual(response.json["averageResolutionHours"], 6.2)
        self.assertEqual(response.json["byPriority"][0], {"priority": "High", "count": 4})
        self.assertEqual(response.json["byCategory"][0], {"category": "Network", "count": 5})

    @patch("backend.app.routes.tickets._connect")
    def test_requester_cannot_view_manager_metrics(self, connect):
        self.sign_in_as(17)
        connection, cursor = self.make_connection((17, 1, "User"))
        connect.return_value = connection

        response = self.client.get("/api/tickets/metrics")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(cursor.execute.call_count, 1)

    @patch("backend.app.routes.tickets._connect")
    def test_create_comment_requires_nonempty_text(self, connect):
        response = self.client.post("/api/tickets/54/comments", json={"text": "  "})

        self.assertEqual(response.status_code, 400)
        connect.assert_not_called()

    @patch("backend.app.routes.tickets._connect")
    def test_manager_can_add_a_comment(self, connect):
        self.sign_in_as(23)
        connection, cursor = self.make_connection((23, 3, "Manager"))
        cursor.fetchone.side_effect = [
            (23, 3, "Manager"),
            (17, None, "Open"),
            (8,),
            (
                8,
                23,
                "Morgan",
                "Manager",
                "Manager",
                "We are looking into this.",
                datetime(2026, 1, 2, tzinfo=timezone.utc),
            ),
        ]
        connect.return_value = connection

        response = self.client.post(
            "/api/tickets/54/comments",
            json={"text": "  We are looking into this.  "},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["comment"]["text"], "We are looking into this.")
        self.assertEqual(cursor.execute.call_args_list[2].args[1], (54, 23, "We are looking into this."))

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
