from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_runtime_initialization_is_secret_safe_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary) / "runtime"
            environment = os.environ.copy()
            environment["MOCKINGBIRD_RUNTIME"] = str(runtime)
            command = [sys.executable, str(ROOT / "mockingbird_cli.py"), "init"]
            subprocess.run(command, env=environment, check=True, capture_output=True, text=True)

            config = runtime / "config.yaml"
            client = runtime / "client.env"
            auth = runtime / "auth"
            self.assertTrue(config.is_file())
            self.assertTrue(client.is_file())
            self.assertTrue(auth.is_dir())
            self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(client.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(auth.stat().st_mode), 0o700)
            self.assertNotIn("__MOCKINGBIRD_API_KEY__", config.read_text())
            self.assertIn("CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN=", client.read_text())

            before = hashlib.sha256(config.read_bytes()).hexdigest()
            subprocess.run(command, env=environment, check=True, capture_output=True, text=True)
            after = hashlib.sha256(config.read_bytes()).hexdigest()
            self.assertEqual(before, after)

    def test_installer_refuses_ambiguous_existing_backup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            runtime = Path(temporary) / "runtime"
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            active = local_bin / "claude"
            backup = local_bin / "claude.pre-mockingbird"
            active.write_text("user-owned active launcher\n")
            backup.write_text("existing backup\n")
            source = Path(temporary) / "official-claude"
            source.write_text("not the pinned binary\n")

            environment = os.environ.copy()
            environment.update(
                HOME=str(home),
                MOCKINGBIRD_RUNTIME=str(runtime),
            )
            result = subprocess.run(
                [sys.executable, str(ROOT / "mockingbird_cli.py"), "install-claude", str(source)],
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("backup already exists", result.stderr)
            self.assertEqual(active.read_text(), "user-owned active launcher\n")
            self.assertEqual(backup.read_text(), "existing backup\n")

    def test_catalog_and_priority_policy_are_exact(self) -> None:
        template = (ROOT / "config" / "config.yaml.template").read_text()
        for model in ("gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra"):
            self.assertEqual(template.count(f'name: "{model}"'), 2)
        self.assertEqual(template.count('protocol: "codex"'), 3)
        self.assertEqual(template.count('protocol: "openai-response"'), 3)
        self.assertEqual(template.count('service_tier: "priority"'), 2)
        self.assertIn('    - "gpt-5.3-codex-spark"', template)
        self.assertNotIn('name: "gpt-5.3-codex-spark"', template)

    def test_release_has_no_runtime_credentials_or_binaries(self) -> None:
        forbidden = {
            ROOT / "config.yaml",
            ROOT / "client.env",
            ROOT / "auth",
            ROOT / "claude-2.1.207",
            ROOT / "2.1.207-mockingbird",
            ROOT / "claude-mockingbird",
            ROOT / "CLIProxyAPI",
        }
        for path in forbidden:
            self.assertFalse(path.exists(), path)
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts:
                continue
            self.assertLess(path.stat().st_size, 2_000_000, path)

    def test_pins_and_patch_contract(self) -> None:
        versions = (ROOT / "versions.env").read_text()
        verifier = (ROOT / "claude" / "verify_claude_2_1_207_selective.py").read_text()
        proxy_patch = (ROOT / "patches" / "custom-models.patch").read_text()
        self.assertIn("85e7e988a392d859f90802ca21fb26e89d3c9ab527f5ed0b08df3955e34d5c83", versions)
        self.assertIn("0e831e65aae5fb1ad734395ab7f22d8c1e84ce081a344c1f2129ce1cb92865c3", verifier)
        self.assertIn('case "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna":', proxy_patch)
        self.assertIn('defaultEffort = "medium"', proxy_patch)
        self.assertNotIn('case "gpt-5.6-sol":\n+\t\t\t\t\tdefaultEffort = "low"', proxy_patch)

    def test_generated_artifacts_are_ignored(self) -> None:
        ignored = (ROOT / ".gitignore").read_text().splitlines()
        for name in ("config.yaml", "client.env", "auth/", "2.1.207-mockingbird", "claude-mockingbird"):
            self.assertIn(name, ignored)


if __name__ == "__main__":
    unittest.main()
