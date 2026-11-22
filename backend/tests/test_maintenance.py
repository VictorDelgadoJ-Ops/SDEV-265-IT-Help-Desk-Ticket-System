import unittest
from unittest.mock import patch

from backend.app import create_app


class MaintenanceRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "GITHUB_MAINTENANCE_REPOSITORY": "example/help-desk",
                "GITHUB_MAINTENANCE_TOKEN": "test-token",
            }
        )
        self.client = self.app.test_client()

    @patch("backend.app.routes.maintenance._current_role", return_value="Manager")
    @patch("backend.app.routes.maintenance._github_get")
    def test_manager_receives_workflow_run_and_check_results(self, github_get, _current_role):
        github_get.side_effect = [
            {
                "workflow_runs": [
                    {
                        "id": 81,
                        "display_title": "Maintenance checks",
                        "status": "completed",
                        "conclusion": "failure",
                        "created_at": "2026-01-02T03:04:05Z",
                        "html_url": "https://github.com/example/help-desk/actions/runs/81",
                    }
                ]
            },
            {
                "jobs": [
                    {
                        "steps": [
                            {
                                "name": "Backend validation tests",
                                "status": "completed",
                                "conclusion": "success",
                            },
                            {
                                "name": "Frontend validation tests",
                                "status": "completed",
                                "conclusion": "success",
                            },
                            {
                                "name": "Python dependency updates",
                                "status": "completed",
                                "conclusion": "failure",
                            },
                            {
                                "name": "Unrelated setup step",
                                "status": "completed",
                                "conclusion": "success",
                            },
                        ]
                    }
                ]
            },
        ]

        response = self.client.get("/api/maintenance/runs")

        self.assertEqual(response.status_code, 200)
        run = response.json["runs"][0]
        self.assertEqual(run["id"], 81)
        self.assertEqual(
            run["checks"],
            [
                {
                    "name": "Backend validation tests",
                    "status": "completed",
                    "conclusion": "success",
                },
                {
                    "name": "Frontend validation tests",
                    "status": "completed",
                    "conclusion": "success",
                },
                {
                    "name": "Python dependency updates",
                    "status": "completed",
                    "conclusion": "failure",
                },
            ],
        )
        self.assertEqual(github_get.call_args_list[0].args[1], "test-token")

    @patch("backend.app.routes.maintenance._current_role", return_value="User")
    @patch("backend.app.routes.maintenance._github_get")
    def test_non_manager_cannot_view_private_workflow_history(self, github_get, _current_role):
        response = self.client.get("/api/maintenance/runs")

        self.assertEqual(response.status_code, 403)
        github_get.assert_not_called()

    @patch("backend.app.routes.maintenance._current_role", return_value="Manager")
    @patch("backend.app.routes.maintenance._github_get")
    def test_missing_token_returns_actionable_configuration_error(
        self, github_get, _current_role
    ):
        self.app.config["GITHUB_MAINTENANCE_TOKEN"] = ""

        response = self.client.get("/api/maintenance/runs")

        self.assertEqual(response.status_code, 503)
        self.assertIn("GITHUB_MAINTENANCE_TOKEN", response.json["error"])
        github_get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
