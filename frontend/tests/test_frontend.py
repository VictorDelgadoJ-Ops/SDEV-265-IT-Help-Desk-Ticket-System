import tempfile
import unittest
from pathlib import Path

from backend.app import create_app


class FrontendServingTests(unittest.TestCase):
    def setUp(self):
        self.frontend_dir = tempfile.TemporaryDirectory()
        frontend_path = Path(self.frontend_dir.name)
        (frontend_path / "index.html").write_text("<main>Help Desk</main>", encoding="utf-8")
        (frontend_path / "assets").mkdir()
        (frontend_path / "assets" / "app.js").write_text("console.log('ready');", encoding="utf-8")
        self.client = create_app(
            {
                "TESTING": True,
                "FRONTEND_DIST": self.frontend_dir.name,
            }
        ).test_client()

    def tearDown(self):
        self.frontend_dir.cleanup()

    def test_root_serves_frontend(self):
        with self.client.get("/") as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Help Desk", response.data)

    def test_frontend_assets_are_served(self):
        with self.client.get("/assets/app.js") as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"console.log", response.data)

    def test_client_routes_fall_back_to_frontend(self):
        with self.client.get("/login") as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Help Desk", response.data)

    def test_unknown_api_routes_remain_not_found(self):
        with self.client.get("/api/not-a-route") as response:
            self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
