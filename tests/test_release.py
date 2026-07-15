from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mockingbird_cli import (
    ACTIVE_WAS_ABSENT_MARKER,
    OFFICIAL_LINK_CREATED_MARKER,
    default_runtime,
    installed_official_binary,
    legacy_runtime,
    migrate_legacy_runtime,
    patch_claude,
    platform_contract,
)


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_default_runtime_is_clone_independent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            environment = os.environ.pop("XDG_STATE_HOME", None)
            try:
                self.assertEqual(default_runtime(home), home / ".local" / "state" / "mockingbird")
                self.assertEqual(legacy_runtime(home), home / "aviary" / "runtime" / "cliproxyapi")
            finally:
                if environment is not None:
                    os.environ["XDG_STATE_HOME"] = environment

    def test_legacy_runtime_migration_is_narrow_and_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            legacy = root / "aviary" / "runtime" / "cliproxyapi"
            destination = root / "state" / "mockingbird"
            (legacy / "auth").mkdir(parents=True)
            (legacy / "config.yaml").write_text("config\n")
            (legacy / "client.env").write_text("client\n")

            self.assertTrue(migrate_legacy_runtime(destination, legacy))
            self.assertFalse(legacy.exists())
            self.assertEqual((destination / "config.yaml").read_text(), "config\n")
            self.assertFalse(migrate_legacy_runtime(destination, legacy))

    def test_installed_official_binary_follows_preserved_link(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            alternate = Path(temporary) / "alternate" / "claude-2.1.210"
            alternate.parent.mkdir(parents=True)
            alternate.write_text("official placeholder\n")
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            (local_bin / "claude-official").symlink_to(alternate)

            self.assertEqual(installed_official_binary(home), alternate.resolve())

    def test_patcher_refuses_source_output_collision(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "2.1.210-mockingbird"
            source.write_text("official placeholder\n")
            with self.assertRaisesRegex(ValueError, "overwrite Claude input in place"):
                patch_claude(source, source)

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

    def test_platform_contract_selects_exact_supported_artifacts(self) -> None:
        linux = platform_contract("Linux", "x86_64")
        darwin = platform_contract("Darwin", "arm64")
        self.assertEqual(linux["id"], "linux-x64")
        self.assertEqual(darwin["id"], "darwin-arm64")
        self.assertNotEqual(linux["official_sha256"], darwin["official_sha256"])
        self.assertEqual(linux["patcher"], "patch_claude_2_1_210_selective.py")
        self.assertEqual(darwin["verifier"], "verify_claude_2_1_210_selective.py")

    def test_platform_contract_rejects_unpinned_hosts(self) -> None:
        for system, machine in (("Darwin", "x86_64"), ("Linux", "arm64"), ("Windows", "AMD64")):
            with self.subTest(system=system, machine=machine):
                with self.assertRaisesRegex(RuntimeError, "unsupported platform"):
                    platform_contract(system, machine)

    def test_local_development_channel_trust_requires_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary) / "runtime"
            environment = os.environ.copy()
            environment["MOCKINGBIRD_RUNTIME"] = str(runtime)
            command = [sys.executable, str(ROOT / "mockingbird_cli.py"), "init"]

            subprocess.run(command, env=environment, check=True, capture_output=True, text=True)
            client = runtime / "client.env"
            self.assertNotIn("CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS", client.read_text())

            environment["MOCKINGBIRD_TRUST_LOCAL_DEVELOPMENT_CHANNELS"] = "1"
            subprocess.run(command, env=environment, check=True, capture_output=True, text=True)
            self.assertIn("CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1", client.read_text())

            environment.pop("MOCKINGBIRD_TRUST_LOCAL_DEVELOPMENT_CHANNELS")
            subprocess.run(command, env=environment, check=True, capture_output=True, text=True)
            self.assertIn("CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1", client.read_text())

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

    def test_patched_binary_install_is_atomic(self) -> None:
        source = (ROOT / "mockingbird_cli.py").read_text()
        self.assertIn('temporary = output.with_name(f".{output.name}.mockingbird.tmp.{os.getpid()}")', source)
        self.assertIn("os.replace(temporary, output)", source)

    def test_uninstall_restores_preserved_launcher(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            launcher = local_bin / "claude-mockingbird"
            launcher.write_text("mockingbird launcher\n")
            (local_bin / "claude").symlink_to(launcher.name)
            backup = local_bin / "claude.pre-mockingbird"
            backup.write_text("original launcher\n")

            environment = os.environ.copy()
            environment["HOME"] = str(home)
            result = subprocess.run(
                [sys.executable, str(ROOT / "mockingbird_cli.py"), "uninstall-claude"],
                env=environment,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertEqual((local_bin / "claude").read_text(), "original launcher\n")
            self.assertFalse(launcher.exists())
            self.assertIn("patched_removed=false", result.stdout)

    def test_uninstall_restores_absent_launcher_and_removes_owned_link(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            runtime = Path(temporary) / "runtime"
            runtime.mkdir()
            (runtime / ACTIVE_WAS_ABSENT_MARKER).write_text("")
            (runtime / OFFICIAL_LINK_CREATED_MARKER).write_text("")
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            official = home / ".local" / "share" / "claude" / "versions" / "2.1.210"
            official.parent.mkdir(parents=True)
            official.write_text("official placeholder\n")
            launcher = local_bin / "claude-mockingbird"
            launcher.write_text("mockingbird launcher\n")
            (local_bin / "claude").symlink_to(launcher.name)
            (local_bin / "claude-official").symlink_to(official)

            environment = os.environ.copy()
            environment.update(HOME=str(home), MOCKINGBIRD_RUNTIME=str(runtime))
            subprocess.run(
                [sys.executable, str(ROOT / "mockingbird_cli.py"), "uninstall-claude"],
                env=environment,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertFalse((local_bin / "claude").exists())
            self.assertFalse((local_bin / "claude-official").exists())
            self.assertFalse(launcher.exists())

    def test_catalog_and_priority_policy_are_exact(self) -> None:
        template = (ROOT / "config" / "config.yaml.template").read_text()
        for model in ("gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra"):
            self.assertEqual(template.count(f'name: "{model}"'), 2)
        self.assertEqual(template.count('protocol: "codex"'), 3)
        self.assertEqual(template.count('protocol: "openai-response"'), 3)
        self.assertEqual(template.count('service_tier: "priority"'), 2)
        self.assertIn('    - "gpt-5.3-codex-spark"', template)
        self.assertNotIn('name: "gpt-5.3-codex-spark"', template)

    def test_model_routing_guidance_covers_the_curated_catalog(self) -> None:
        patcher = (ROOT / "claude" / "patch_claude_2_1_210_selective.py").read_text()
        readme = (ROOT / "README.md").read_text()
        self.assertIn("Claude Haiku 4.5 < Sonnet 5 < Opus 4.8 < Fable 5", patcher)
        self.assertIn("GPT-5.6 Luna < Terra < Sol", patcher)
        self.assertIn("token-efficient multi-step engineering/agentic tools:", patcher)
        self.assertIn('b"Grok 4.5; verify facts.', patcher)
        for model in ("gpt-5.6-luna", "gpt-5.6-terra", "gpt-5.6-sol", "grok-4.5"):
            self.assertIn(model, patcher)
            self.assertIn(model, readme)

    def test_release_has_no_runtime_credentials_or_binaries(self) -> None:
        forbidden = {
            ROOT / "config.yaml",
            ROOT / "client.env",
            ROOT / "auth",
            ROOT / "claude-2.1.210",
            ROOT / "2.1.210-mockingbird",
            ROOT / "claude-mockingbird",
            ROOT / "CLIProxyAPI",
        }
        for path in forbidden:
            self.assertFalse(path.exists(), path)
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts:
                continue
            self.assertLess(path.stat().st_size, 2_000_000, path)
            prefix = path.read_bytes()[:8]
            executable_magics = (
                b"\x7fELF",
                b"MZ",
                b"\xfe\xed\xfa\xce",
                b"\xce\xfa\xed\xfe",
                b"\xfe\xed\xfa\xcf",
                b"\xcf\xfa\xed\xfe",
            )
            archive_magics = (b"PK\x03\x04", b"\x1f\x8b", b"!<arch>\n")
            self.assertFalse(prefix.startswith(executable_magics + archive_magics), path)

        workflows = ROOT / ".github" / "workflows"
        if workflows.is_dir():
            publishing_markers = ("actions/upload-artifact", "docker push", "gh release create")
            for path in workflows.rglob("*"):
                if path.is_file():
                    content = path.read_text(errors="replace")
                    self.assertFalse(any(marker in content for marker in publishing_markers), path)

        compose = (ROOT / "compose.yaml").read_text()
        self.assertIn("pull_policy: never", compose)

    def test_public_repository_metadata_is_present(self) -> None:
        for name in ("LICENSE", "CONTRIBUTING.md", "SECURITY.md"):
            self.assertTrue((ROOT / name).is_file(), name)
        readme = (ROOT / "README.md").read_text()
        notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text()
        security = (ROOT / "SECURITY.md").read_text()
        self.assertIn("Use at your own risk", readme)
        self.assertIn("does not attempt to hide changes", readme)
        self.assertIn("does not attempt to evade detection", notices)
        self.assertIn("does not automatically receive later upstream security", security)

    def test_pins_and_patch_contract(self) -> None:
        versions = (ROOT / "versions.env").read_text()
        verifier = (ROOT / "claude" / "verify_claude_2_1_210_selective.py").read_text()
        proxy_patch = (ROOT / "patches" / "custom-models.patch").read_text()
        for digest in (
            "e7d2ceb53ed4c2ced1fe7fc1c6331c98dc5f7b4c9b2722d9c5fa3dd5dff6f719",
            "f8eb12813a39a67ee6819a6177ce92bc949517318cd9d136f8241c5e4da27d80",
            "1b471d62d1117482689d75447f5e050c640da717a5a3c91e6c13792450f8c662",
            "6cbf9dd5b774def0bf844e61773932b55ea4efea5bde277c5fd71ba97b6bd467",
        ):
            self.assertIn(digest, versions + verifier)
        patcher = (ROOT / "claude" / "patch_claude_2_1_210_selective.py").read_text()
        self.assertIn("CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS", patcher)
        client_patch = (ROOT / "claude" / "patch_claude_2_1_210.py").read_text()
        self.assertIn('"linux-x86_64"', client_patch)
        self.assertIn('"darwin-arm64"', client_patch)
        self.assertIn('string = f"{validator}.string()".encode()', client_patch)
        self.assertNotIn('string = b"E.string()"', client_patch)
        self.assertIn("toReversed(),new Set", client_patch)
        self.assertIn('source:u?"model-default":"auto"', client_patch)
        self.assertNotIn('i[0].kind==="server"&&i[0].name===', patcher)
        binary_support = (ROOT / "claude" / "bun_executable.py").read_text()
        self.assertIn("__BUN", binary_support)
        self.assertIn("codesign", binary_support)
        self.assertTrue((ROOT / "claude" / "macos-entitlements.plist").is_file())
        self.assertIn('claudeCodePinnedUserAgent  = "claude-cli/2.1.210"', proxy_patch)
        self.assertIn("foreign platform schema marker present", verifier)
        self.assertIn('case "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna":', proxy_patch)
        self.assertIn('defaultEffort = "medium"', proxy_patch)
        self.assertIn('result["auto_compact_window"] = maxInput - 4200', proxy_patch)
        self.assertIn('{"temporary-272k", 272000}, {"restored-372k", 372000}', proxy_patch)
        self.assertIn('result["auto_compact_window"] = 433000', proxy_patch)
        self.assertIn('bridgePinnedClaudeCodeCompaction', proxy_patch)
        self.assertIn('xaiCompactBaseURL', proxy_patch)
        self.assertIn('x-grok-model-override', proxy_patch)
        self.assertIn('Claude response input_tokens = %d, want 20', proxy_patch)
        self.assertIn('Claude response output_tokens = %d, want 3', proxy_patch)
        self.assertIn('falling back to plaintext summary', proxy_patch)
        self.assertIn('/responses/compact', proxy_patch)
        self.assertNotIn('case "gpt-5.6-sol":\n+\t\t\t\t\tdefaultEffort = "low"', proxy_patch)

    def test_darwin_patch_never_injects_linux_validator_symbol(self) -> None:
        claude_dir = ROOT / "claude"
        sys.path.insert(0, str(claude_dir))
        try:
            patch_module = __import__("patch_claude_2_1_210")
            replacements = [replacement for _, replacement in patch_module.PATCHES["darwin-arm64"]]
        finally:
            sys.path.remove(str(claude_dir))
        self.assertIn(b"v.string()", replacements)
        self.assertNotIn(b"E.string()", replacements)

    def test_generated_artifacts_are_ignored(self) -> None:
        ignored = (ROOT / ".gitignore").read_text().splitlines()
        for name in (
            "config.yaml",
            "client.env",
            "auth/",
            "claude-[0-9]*",
            "[0-9]*.[0-9]*.[0-9]*",
            "[0-9]*.[0-9]*.[0-9]*-mockingbird",
            "claude-mockingbird",
        ):
            self.assertIn(name, ignored)


if __name__ == "__main__":
    unittest.main()
