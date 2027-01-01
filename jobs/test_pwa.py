import json

from django.test import SimpleTestCase


class PWATests(SimpleTestCase):
    def test_manifest_is_installable_shape(self):
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/manifest+json", response["Content-Type"])
        data = json.loads(response.content)
        self.assertEqual(data["name"], "MJBodyshop")
        self.assertEqual(data["short_name"], "MJBodyshop")
        self.assertEqual(data["start_url"], "/")
        self.assertEqual(data["scope"], "/")
        self.assertEqual(data["display"], "standalone")
        sizes = {icon["sizes"] for icon in data["icons"]}
        self.assertEqual(sizes, {"192x192", "512x512"})
        for icon in data["icons"]:
            self.assertIn("maskable", icon["purpose"])

    def test_service_worker_root_scope_and_network_first(self):
        response = self.client.get("/service-worker.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("javascript", response["Content-Type"])
        self.assertEqual(response["Service-Worker-Allowed"], "/")
        body = response.content.decode()
        self.assertIn("/offline/", body)
        self.assertIn('request.mode === "navigate"', body)

    def test_offline_page(self):
        response = self.client.get("/offline/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You are offline")

    def test_icons_are_pngs(self):
        for path in ("/pwa-icon-192.png", "/pwa-icon-512.png"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/png")
            self.assertTrue(response.content.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_html_pages_get_manifest_and_registration(self):
        response = self.client.get("/login/")
        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, "/manifest.webmanifest")
        self.assertContains(response, 'name="theme-color"')
        self.assertContains(response, "serviceWorker")
        self.assertContains(response, "/service-worker.js")

    def test_non_html_responses_untouched(self):
        response = self.client.get("/manifest.webmanifest")
        self.assertNotIn(b"serviceWorker", response.content)
