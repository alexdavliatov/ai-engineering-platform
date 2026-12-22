"""Live tests against a freshly bootstrapped local stack with no provider credentials."""

import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from gateway import BASE, STATE, call, settings


def completion(key, model="demo"):
    return call(
        "/v1/chat/completions",
        {"model": model, "messages": [{"role": "user", "content": "synthetic"}]},
        key=key,
        headers=True,
    )


class Gateway(unittest.TestCase):
    def test_auth(self):
        with self.assertRaises(HTTPError) as error:
            call("/v1/models", key="invalid")
        error.exception.close()
        self.assertIn(error.exception.code, [401, 403])

    def test_routes(self):
        key = (STATE / "keys/backend-team-implementation").read_text()
        for model, fixture in [
            ("demo", "fixture-a"),
            ("demo-b", "fixture-b"),
            ("demo-failover", "fixture-a"),
        ]:
            result, headers = completion(key, model)
            self.assertEqual(
                result["choices"][0]["message"]["content"],
                "Synthetic response from " + fixture,
            )
            self.assertGreater(float(headers["x-litellm-response-cost"]), 0)
            if model == "demo-failover":
                self.assertEqual(headers.get("x-litellm-attempted-fallbacks"), "1")

    def test_access(self):
        key = (STATE / "keys/mobile-team-review").read_text()
        completion(key)
        with self.assertRaises(HTTPError) as error:
            completion(key, "demo-b")
        error.exception.close()
        self.assertEqual(error.exception.code, 403)
        with self.assertRaises(HTTPError) as error:
            call("/team/list", key=settings()["WEBUI_GATEWAY_KEY"])
        error.exception.close()
        self.assertIn(error.exception.code, [401, 403])

    def test_metrics_reader(self):
        key = (STATE / "metrics.key").read_text()
        with urlopen(
            Request(BASE + "/metrics/", headers={"Authorization": "Bearer " + key}),
            timeout=10,
        ) as r:
            self.assertEqual(r.status, 200)
        with self.assertRaises(HTTPError) as error:
            completion(key)
        error.exception.close()
        self.assertEqual(error.exception.code, 403)

    def test_budget(self):
        key = call("/key/generate", {"models": ["demo"], "max_budget": 0.0001})["key"]
        self.addCleanup(call, "/key/delete", {"keys": [key]})
        completion(key)
        for _ in range(25):
            time.sleep(2)
            try:
                completion(key)
            except HTTPError as e:
                with e:
                    self.assertIn(e.code, [400, 403, 422, 429])
                    self.assertTrue(b"budget" in e.read().lower())
                return
        self.fail("Synthetic budget was not enforced within 50s")
