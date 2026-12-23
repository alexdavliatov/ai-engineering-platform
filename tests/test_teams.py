"""Live rotation and revocation against a disposable team and key directory."""

import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import teams
from gateway import call

TEAM = {
    "name": "Self-test",
    "models": ["demo"],
    "budget": 1,
    "rpm": 10,
    "individual": "dev00",
    "use_case": "rotation",
}


class Lifecycle(unittest.TestCase):
    def setUp(self):
        # A unique name keeps cleanup away from any team this test did not create.
        self.slug = "selftest_" + uuid.uuid4().hex
        self.alias = self.slug + "-team-rotation"
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.keys = Path(folder.name) / "keys"
        policy = Path(folder.name) / "teams.json"
        policy.write_text(json.dumps({self.slug: TEAM}))
        for name, value in (("KEYS", self.keys), ("POLICY", policy)):
            patcher = patch.object(teams, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.remove_team)
        self.run_cli("apply")

    def remove_team(self):
        ids = [
            t["team_id"]
            for t in call("/team/list")
            if t["team_alias"] == "reference-" + self.slug
        ]
        if ids:
            call("/team/delete", {"team_ids": ids})

    def run_cli(self, *args):
        with patch("sys.argv", ["teams.py", *args]), patch("builtins.print"):
            teams.main()

    def key(self):
        return (self.keys / self.alias).read_text()

    def assert_rejected(self, key):
        with self.assertRaises(HTTPError) as error:
            call("/v1/models", key=key)
        error.exception.close()
        self.assertEqual(error.exception.code, 401)

    def test_rotate_replaces_key(self):
        old = self.key()
        self.run_cli("rotate", self.alias)
        self.assertNotEqual(self.key(), old)
        call("/v1/models", key=self.key())
        self.assert_rejected(old)

    def test_revoke_survives_reapply(self):
        old = self.key()
        self.run_cli("revoke", self.alias)
        self.assert_rejected(old)
        self.run_cli("apply")
        self.assertFalse((self.keys / self.alias).exists())

    def test_unknown_alias(self):
        with patch("sys.stderr"), self.assertRaises(SystemExit) as error:
            self.run_cli("rotate", "selftest-nobody-rotation")
        self.assertEqual(error.exception.code, 2)
