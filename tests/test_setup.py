"""Check the explicit opt-in boundary without contacting any provider."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from gateway import ROOT


class Setup(unittest.TestCase):
    def test_bootstrap_and_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("setup.sh", ".env.example", "litellm-config.yaml"):
                shutil.copy(ROOT / name, root)
            shutil.copytree(ROOT / "providers", root / "providers")
            shutil.copytree(ROOT / "cliproxy", root / "cliproxy")
            (root / "scripts").mkdir()
            shutil.copy(ROOT / "scripts/setup_local.py", root / "scripts")

            def setup(*flags):
                return subprocess.run(
                    ["./setup.sh", *flags],
                    cwd=root,
                    capture_output=True,
                    check=True,
                    text=True,
                ).stdout

            output = setup()
            env = root / ".env"
            initial = env.read_text()
            self.assertEqual(env.stat().st_mode & 0o777, 0o600)
            master = initial.split("LITELLM_MASTER_KEY=")[1].splitlines()[0]
            self.assertTrue(master.startswith("sk-"))
            self.assertNotIn(master, output)
            setup()
            self.assertEqual(env.read_text(), initial)
            env.write_text(
                initial.replace("PLATFORM_OPENAI_KEY=", "PLATFORM_OPENAI_KEY=synthetic")
            )
            setup("--live", "--ollama")
            routes = root / ".local/routes.yaml"
            self.assertIn("openai/gpt-5.5", routes.read_text())
            self.assertIn("ollama/llama3.1", routes.read_text())
            self.assertNotIn("anthropic/", routes.read_text())
            setup()
            self.assertEqual(
                routes.read_text(), (root / "litellm-config.yaml").read_text()
            )
            proxy = root / ".local/cliproxy.yaml"
            self.assertFalse(proxy.exists())
            # Also upgrade an .env created before the option existed.
            env.write_text(env.read_text().replace("PLATFORM_CLIPROXY_KEY=\n", ""))
            output = setup("--cliproxy")
            after = env.read_text()
            key = after.split("PLATFORM_CLIPROXY_KEY=")[1].splitlines()[0]
            self.assertTrue(key.startswith("sk-cliproxy-"))
            self.assertNotIn(key, output)
            self.assertIn(f'"{key}"', proxy.read_text())
            self.assertEqual(env.stat().st_mode & 0o777, 0o600)
            self.assertIn(master, after)
            self.assertIn("http://cliproxy:8317", routes.read_text())
            self.assertNotIn("api-key:", proxy.read_text())
            setup("--cliproxy")
            self.assertEqual(env.read_text(), after)
            env.write_text(after + "PLATFORM_CLIPROXY_ANTHROPIC_KEY=synthetic\n")
            setup("--cliproxy")
            self.assertIn('api-key: "synthetic"', proxy.read_text())
            setup()
            self.assertNotIn("cliproxy", routes.read_text())
