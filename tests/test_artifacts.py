from __future__ import annotations

import http.server
import json
import os
import platform
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from mockingbird_cli import ROOT, VERSIONS, sha256


ARTIFACTS = {
    "linux-x64": {
        "env": "MOCKINGBIRD_TEST_LINUX_X64",
        "kind": "linux-x86_64",
        "official": "CLAUDE_CODE_LINUX_X64_OFFICIAL_SHA256",
        "patched": "CLAUDE_CODE_LINUX_X64_PATCHED_SHA256",
    },
    "darwin-arm64": {
        "env": "MOCKINGBIRD_TEST_DARWIN_ARM64",
        "kind": "darwin-arm64",
        "official": "CLAUDE_CODE_DARWIN_ARM64_OFFICIAL_SHA256",
        "patched": "CLAUDE_CODE_DARWIN_ARM64_PATCHED_SHA256",
    },
}


def native_platform_id() -> str | None:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "linux" and machine in {"x86_64", "amd64"}:
        return "linux-x64"
    if system == "darwin" and machine in {"arm64", "aarch64"}:
        return "darwin-arm64"
    return None


def run_none_effort_request(
    artifact: Path, model: str
) -> tuple[list[dict[str, object]], subprocess.CompletedProcess[str]]:
    captured: list[dict[str, object]] = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def do_GET(self) -> None:
            body = json.dumps({"data": [{"id": model}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            captured.append(json.loads(self.rfile.read(length)))
            body = json.dumps(
                {
                    "type": "error",
                    "error": {
                        "type": "invalid_request_error",
                        "message": "request captured",
                    },
                }
            ).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with (
        socketserver.TCPServer(("127.0.0.1", 0), Handler) as server,
        tempfile.TemporaryDirectory(prefix="mockingbird-none-effort-home-") as home,
    ):
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            environment = {
                "HOME": home,
                "PATH": os.environ["PATH"],
                "LANG": "C.UTF-8",
                "DISABLE_UPDATES": "1",
                "CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS": "1",
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            }
            endpoint = f"http://127.0.0.1:{server.server_address[1]}"
            if model.startswith("claude-") or model == "fable":
                environment.update(
                    ANTHROPIC_BASE_URL=endpoint,
                    ANTHROPIC_AUTH_TOKEN="local-test-token",
                )
            else:
                environment.update(
                    CLAUDE_CODE_CUSTOM_MODEL_BASE_URL=endpoint,
                    CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN="local-test-token",
                    CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY="1",
                )
            completed = subprocess.run(
                [
                    str(artifact),
                    "-p",
                    "--model",
                    model,
                    "--effort",
                    "none",
                    "--output-format",
                    "json",
                    "Reply with ok.",
                ],
                check=False,
                capture_output=True,
                text=True,
                env=environment,
                timeout=30,
            )
        finally:
            server.shutdown()
            worker.join()

    return captured, completed


class ArtifactTests(unittest.TestCase):
    def test_explicit_release_artifacts_patch_and_verify_deterministically(self) -> None:
        required = {
            item.strip()
            for item in os.environ.get("MOCKINGBIRD_REQUIRED_ARTIFACTS", "").split(",")
            if item.strip()
        }
        unknown = required - ARTIFACTS.keys()
        self.assertFalse(unknown, f"unknown required artifacts: {sorted(unknown)}")

        supplied = {
            platform_id: Path(value)
            for platform_id, contract in ARTIFACTS.items()
            if (value := os.environ.get(contract["env"]))
        }
        missing = sorted(required - supplied.keys())
        self.assertFalse(
            missing,
            "required release artifacts were not supplied: " + ", ".join(missing),
        )
        if not supplied:
            self.skipTest(
                "artifact certification not requested; set MOCKINGBIRD_TEST_LINUX_X64 "
                "and/or MOCKINGBIRD_TEST_DARWIN_ARM64"
            )

        version_slug = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
        patcher = ROOT / "claude" / f"patch_claude_{version_slug}_selective.py"
        verifier = ROOT / "claude" / f"verify_claude_{version_slug}_selective.py"
        self.assertTrue(patcher.is_file(), patcher)
        self.assertTrue(verifier.is_file(), verifier)

        for platform_id, source in supplied.items():
            contract = ARTIFACTS[platform_id]
            with self.subTest(platform=platform_id):
                self.assertTrue(source.is_file(), source)
                self.assertEqual(sha256(source), VERSIONS[contract["official"]])

                with tempfile.TemporaryDirectory(prefix=f"mockingbird-{platform_id}-") as temporary:
                    outputs = [
                        Path(temporary) / "claude-first",
                        Path(temporary) / "claude-second",
                    ]
                    for output in outputs:
                        patched = subprocess.run(
                            [sys.executable, str(patcher), str(source), str(output)],
                            cwd=ROOT / "claude",
                            check=True,
                            capture_output=True,
                            text=True,
                        )
                        self.assertIn(f"kind={contract['kind']}", patched.stdout)
                        verified = subprocess.run(
                            [sys.executable, str(verifier), str(output)],
                            cwd=ROOT / "claude",
                            check=True,
                            capture_output=True,
                            text=True,
                        )
                        self.assertIn(f"kind={contract['kind']}", verified.stdout)
                        self.assertEqual(sha256(output), VERSIONS[contract["patched"]])

                    self.assertEqual(sha256(outputs[0]), sha256(outputs[1]))
                    if platform_id == native_platform_id():
                        startup = subprocess.run(
                            [str(outputs[0]), "--version"],
                            check=True,
                            capture_output=True,
                            text=True,
                            timeout=30,
                        )
                        self.assertEqual(
                            startup.stdout.strip(),
                            f"{VERSIONS['CLAUDE_CODE_VERSION']}m (Claude Code)",
                        )
                        help_text = subprocess.run(
                            [str(outputs[0]), "--help"],
                            check=True,
                            capture_output=True,
                            text=True,
                            timeout=30,
                        ).stdout
                        self.assertIn(
                            "(none, low, medium, high, xhigh, max)",
                            help_text,
                        )
                        captured, completed = run_none_effort_request(
                            outputs[0], "gpt-5.6-sol"
                        )
                        self.assertNotEqual(completed.returncode, 0)
                        self.assertEqual(len(captured), 1)
                        request = captured[0]
                        self.assertEqual(request["model"], "gpt-5.6-sol")
                        self.assertEqual(request["thinking"], {"type": "disabled"})
                        self.assertNotIn("output_config", request)

                        with tempfile.TemporaryDirectory(
                            prefix="mockingbird-effort-help-home-"
                        ) as home:
                            environment = {
                                "HOME": home,
                                "PATH": os.environ["PATH"],
                                "LANG": "C.UTF-8",
                                "DISABLE_UPDATES": "1",
                                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                            }
                            supported_help = subprocess.run(
                                [
                                    str(outputs[0]),
                                    "-p",
                                    "--model",
                                    "gpt-5.6-sol",
                                    "/effort help",
                                    "--output-format",
                                    "text",
                                ],
                                check=True,
                                capture_output=True,
                                text=True,
                                env={
                                    **environment,
                                    "CLAUDE_CODE_CUSTOM_MODEL_BASE_URL": (
                                        "http://127.0.0.1:9"
                                    ),
                                    "CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN": "local",
                                },
                                timeout=30,
                            ).stdout
                        self.assertIn(
                            "Usage: /effort [none|low|medium|high|xhigh|max",
                            supported_help,
                        )


if __name__ == "__main__":
    unittest.main()
