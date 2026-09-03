from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "provider_smoke",
    ROOT / "scripts" / "provider_smoke.py",
)
assert SPEC is not None and SPEC.loader is not None
provider_smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(provider_smoke)


class ProviderSmokeTests(unittest.TestCase):
    def test_payload_requires_exact_marker_and_model_usage(self) -> None:
        provider_smoke.validate_payload(
            {
                "result": provider_smoke.MARKER,
                "modelUsage": {
                    provider_smoke.MODEL: {
                        "inputTokens": 1,
                        "outputTokens": 1,
                    }
                },
            }
        )
        for payload in (
            {},
            {"result": "almost", "modelUsage": {provider_smoke.MODEL: {}}},
            {"result": provider_smoke.MARKER, "modelUsage": {}},
            {
                "result": provider_smoke.MARKER,
                "modelUsage": {provider_smoke.MODEL: None},
            },
            {
                "result": provider_smoke.MARKER,
                "modelUsage": {
                    provider_smoke.MODEL: {
                        "inputTokens": 0,
                        "outputTokens": 0,
                    }
                },
            },
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    provider_smoke.validate_payload(payload)

    def test_smoke_requires_explicit_usage_authorization(self) -> None:
        with (
            mock.patch.dict(os.environ, {}, clear=True),
            mock.patch.object(sys, "argv", ["provider-smoke", "--artifact", "/tmp/claude"]),
            mock.patch("subprocess.run") as run_mock,
        ):
            with self.assertRaisesRegex(SystemExit, "provider smoke is disabled"):
                provider_smoke.main()
        run_mock.assert_not_called()

    def test_smoke_is_timeout_bounded_and_never_retries(self) -> None:
        payload = {
            "result": provider_smoke.MARKER,
            "modelUsage": {
                provider_smoke.MODEL: {
                    "inputTokens": 1,
                    "outputTokens": 1,
                }
            },
        }
        completed = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=json.dumps(payload),
            stderr="",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            runtime.mkdir()
            (runtime / "client.env").write_text(
                "CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN=secret\n"
            )
            artifact = root / "claude"
            artifact.write_text("placeholder\n")
            with (
                mock.patch.dict(
                    os.environ,
                    {"MOCKINGBIRD_ALLOW_PROVIDER_SMOKE": "1"},
                    clear=True,
                ),
                mock.patch.object(
                    sys,
                    "argv",
                    ["provider-smoke", "--artifact", str(artifact)],
                ),
                mock.patch.object(provider_smoke, "RUNTIME", runtime),
                mock.patch.object(
                    provider_smoke,
                    "installed_official_binary",
                    return_value=root / "official",
                ),
                mock.patch.object(
                    provider_smoke,
                    "platform_contract",
                    return_value={
                        "id": "darwin-arm64",
                        "patched_sha256": "expected",
                    },
                ),
                mock.patch.object(provider_smoke, "sha256", return_value="expected"),
                mock.patch.object(
                    provider_smoke,
                    "load_client_environment",
                    return_value={},
                ),
                mock.patch("subprocess.run", return_value=completed) as run_mock,
                redirect_stdout(StringIO()) as stdout,
            ):
                provider_smoke.main()

        run_mock.assert_called_once()
        command = run_mock.call_args.args[0]
        effort_index = command.index("--effort")
        self.assertEqual(command[effort_index + 1], "none")
        self.assertEqual(
            run_mock.call_args.kwargs["timeout"],
            provider_smoke.TIMEOUT_SECONDS,
        )
        self.assertIn("retries=0", stdout.getvalue())

    def test_linux_smoke_mounts_credentials_read_only_without_exposing_them(self) -> None:
        payload = {
            "result": provider_smoke.MARKER,
            "modelUsage": {
                provider_smoke.MODEL: {"inputTokens": 1, "outputTokens": 1}
            },
        }
        completed = subprocess.CompletedProcess(
            args=[], returncode=0, stdout=json.dumps(payload), stderr=""
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            runtime.mkdir()
            client_env = runtime / "client.env"
            client_env.write_text("CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN=secret\n")
            artifact = root / "claude-linux"
            artifact.write_text("placeholder\n")
            with (
                mock.patch.dict(
                    os.environ,
                    {
                        "MOCKINGBIRD_ALLOW_PROVIDER_SMOKE": "1",
                        "MOCKINGBIRD_RUNTIME": str(runtime),
                    },
                    clear=True,
                ),
                mock.patch.object(
                    sys,
                    "argv",
                    ["provider-smoke", "--docker-linux-artifact", str(artifact)],
                ),
                mock.patch.object(provider_smoke, "RUNTIME", runtime),
                mock.patch("subprocess.run", return_value=completed) as run_mock,
                mock.patch.object(
                    provider_smoke,
                    "sha256",
                    return_value=provider_smoke.VERSIONS[
                        "CLAUDE_CODE_LINUX_X64_PATCHED_SHA256"
                    ],
                ),
                redirect_stdout(StringIO()),
            ):
                provider_smoke.main()

        command = run_mock.call_args.args[0]
        self.assertEqual(command[:3], ["docker", "run", "--rm"])
        self.assertIn(f"{client_env}:/client.env:ro", command)
        self.assertIn(f"{artifact}:/claude:ro", command)
        for hardening_argument in (
            "--pull=never",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
        ):
            self.assertIn(hardening_argument, command)
        self.assertIn(f"--user={os.getuid()}:{os.getgid()}", command)
        self.assertIn(provider_smoke.LINUX_SMOKE_IMAGE, command)
        self.assertIn("--effort", command)
        self.assertEqual(command[command.index("--effort") + 1], "none")
        self.assertNotIn("secret", " ".join(command))

    def test_client_environment_does_not_inherit_unrelated_host_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            client_env = Path(temporary) / "client.env"
            client_env.write_text(
                "CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN=client-token\n"
            )
            with mock.patch.dict(
                os.environ,
                {
                    "HOME": "/tmp/home",
                    "PATH": "/usr/bin",
                    "UNRELATED_SECRET": "must-not-leak",
                },
                clear=True,
            ):
                environment = provider_smoke.load_client_environment(client_env)

        self.assertEqual(
            environment["CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN"],
            "client-token",
        )
        self.assertEqual(environment["HOME"], "/tmp/home")
        self.assertNotIn("UNRELATED_SECRET", environment)


if __name__ == "__main__":
    unittest.main()
