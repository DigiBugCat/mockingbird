from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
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
                            f"{VERSIONS['CLAUDE_CODE_VERSION']} (Claude Code)",
                        )


if __name__ == "__main__":
    unittest.main()
