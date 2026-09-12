from __future__ import annotations

import hashlib
import importlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from mockingbird_cli import (
    ACTIVE_WAS_ABSENT_MARKER,
    DOCTOR_DOCKER_TIMEOUT_SECONDS,
    DOCTOR_EGRESS_HOSTS,
    OFFICIAL_LINK_CREATED_MARKER,
    VERSIONS,
    DoctorError,
    default_runtime,
    doctor,
    extract_api_key,
    generated_launcher_target,
    installed_official_binary,
    legacy_runtime,
    main,
    migrate_legacy_runtime,
    patch_claude,
    platform_contract,
    proxy_health,
    verify_live_catalog,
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
            root = Path(temporary).resolve()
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
            alternate = (
                Path(temporary)
                / "alternate"
                / f"claude-{VERSIONS['CLAUDE_CODE_VERSION']}"
            )
            alternate.parent.mkdir(parents=True)
            alternate.write_text("official placeholder\n")
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            (local_bin / "claude-official").symlink_to(alternate)

            self.assertEqual(installed_official_binary(home), alternate.resolve())

    def test_patcher_refuses_source_output_collision(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = (
                Path(temporary)
                / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
            )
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
        script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
        self.assertEqual(
            linux["patcher"], f"patch_claude_{script_version}_selective.py"
        )
        self.assertEqual(
            darwin["patcher"], f"patch_claude_{script_version}_selective.py"
        )
        self.assertEqual(darwin["verifier"], f"verify_claude_{script_version}_selective.py")

    def test_platform_contract_rejects_unpinned_hosts(self) -> None:
        for system, machine in (
            ("Darwin", "x86_64"),
            ("Linux", "arm64"),
            ("Windows", "AMD64"),
        ):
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

    def test_doctor_checks_local_health_and_bounded_container_egress(self) -> None:
        completed = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout="egress=chatgpt.com:443 ok\negress=api.x.ai:443 ok\n",
            stderr="",
        )
        with (
            mock.patch(
                "mockingbird_cli.proxy_health",
                return_value={"ok": True, "status": 200, "body": '{"status":"ok"}'},
            ),
            mock.patch("mockingbird_cli.compose", return_value=completed) as compose_mock,
            redirect_stdout(StringIO()) as stdout,
        ):
            doctor()

        self.assertIn("local_proxy=ok status=200", stdout.getvalue())
        self.assertIn("egress=chatgpt.com:443 ok", stdout.getvalue())
        self.assertIn("egress=api.x.ai:443 ok", stdout.getvalue())
        self.assertIn("doctor=ok (no credentials read", stdout.getvalue())

        call = compose_mock.call_args
        self.assertEqual(call.args[:5], ("exec", "-T", "cliproxyapi", "/bin/bash", "-c"))
        self.assertEqual(call.args[-2:], DOCTOR_EGRESS_HOSTS)
        self.assertEqual(call.kwargs["timeout"], DOCTOR_DOCKER_TIMEOUT_SECONDS)
        self.assertTrue(call.kwargs["capture_output"])
        self.assertFalse(call.kwargs["check"])
        self.assertNotIn("Authorization", call.args[5])
        self.assertNotIn("api-key", call.args[5])

    def test_proxy_health_requires_valid_json_ok_contract(self) -> None:
        response = mock.MagicMock()
        response.status = 200
        response.__enter__.return_value = response

        for body, expected_error in (
            (b"not json", "invalid proxy health response"),
            (b'{"status":"degraded"}', "proxy health status is not ok"),
            (b'{"unrelated":"service"}', "proxy health status is not ok"),
        ):
            with self.subTest(body=body):
                response.read.return_value = body
                with mock.patch("mockingbird_cli.urllib.request.urlopen", return_value=response):
                    health = proxy_health()
                self.assertFalse(health["ok"])
                self.assertEqual(health["error"], expected_error)

    def test_proxy_health_rejects_and_redacts_credential_bearing_url(self) -> None:
        unsafe_url = "http://secret-user:secret-password@127.0.0.1:8317"
        with (
            mock.patch("mockingbird_cli.PROXY_URL", unsafe_url),
            mock.patch("mockingbird_cli.urllib.request.urlopen") as urlopen_mock,
        ):
            health = proxy_health()

        self.assertFalse(health["ok"])
        self.assertEqual(health["error"], "invalid or credential-bearing proxy URL")
        self.assertNotIn("secret-user", str(health))
        self.assertNotIn("secret-password", str(health))
        urlopen_mock.assert_not_called()

    def test_doctor_fails_fast_when_docker_daemon_hangs(self) -> None:
        with (
            mock.patch(
                "mockingbird_cli.proxy_health",
                return_value={"ok": True, "status": 200, "body": '{"status":"ok"}'},
            ),
            mock.patch(
                "mockingbird_cli.compose",
                side_effect=subprocess.TimeoutExpired(
                    cmd=["docker", "compose"],
                    timeout=DOCTOR_DOCKER_TIMEOUT_SECONDS,
                ),
            ) as compose_mock,
            redirect_stdout(StringIO()) as stdout,
        ):
            with self.assertRaisesRegex(
                DoctorError,
                rf"timed out after {DOCTOR_DOCKER_TIMEOUT_SECONDS}s.*daemon may be unresponsive",
            ):
                doctor()

        self.assertIn("local_proxy=ok status=200", stdout.getvalue())
        self.assertEqual(compose_mock.call_args.kwargs["timeout"], DOCTOR_DOCKER_TIMEOUT_SECONDS)

    def test_doctor_aggregates_local_and_egress_failures(self) -> None:
        completed = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="egress=chatgpt.com:443 ok\n",
            stderr="egress=api.x.ai:443 failed exit=124\n",
        )
        with (
            mock.patch(
                "mockingbird_cli.proxy_health",
                return_value={"ok": False, "error": "<urlopen error connection refused>"},
            ),
            mock.patch("mockingbird_cli.compose", return_value=completed),
            redirect_stdout(StringIO()) as stdout,
            redirect_stderr(StringIO()) as stderr,
        ):
            with self.assertRaisesRegex(
                DoctorError,
                "local proxy is not healthy; Docker egress probe exited with status 1",
            ):
                doctor()

        self.assertIn("local_proxy=failed", stdout.getvalue())
        self.assertIn("egress=chatgpt.com:443 ok", stdout.getvalue())
        self.assertIn("egress=api.x.ai:443 failed exit=124", stderr.getvalue())

    def test_doctor_cli_failure_exits_nonzero_with_clear_message(self) -> None:
        with (
            mock.patch.object(sys, "argv", ["mockingbird", "doctor"]),
            mock.patch(
                "mockingbird_cli.doctor",
                side_effect=DoctorError("Docker egress probe timed out after 20s"),
            ),
            redirect_stderr(StringIO()) as stderr,
        ):
            with self.assertRaises(SystemExit) as raised:
                main()

        self.assertEqual(raised.exception.code, 1)
        self.assertIn(
            "doctor=failed (Docker egress probe timed out after 20s)",
            stderr.getvalue(),
        )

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

    def test_installer_advances_owned_official_link_during_upgrade(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            home = root / "home"
            runtime = root / "runtime"
            runtime.mkdir()
            (runtime / OFFICIAL_LINK_CREATED_MARKER).write_text("")
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            launcher = local_bin / "claude-mockingbird"
            old_patched = root / "versions" / "old-mockingbird"
            launcher.write_text(
                f"#!/bin/sh\nexec {old_patched} \"$@\"\n"
            )
            (local_bin / "claude").symlink_to(launcher.name)

            old_source = root / "versions" / "old"
            new_source = root / "versions" / VERSIONS["CLAUDE_CODE_VERSION"]
            old_source.parent.mkdir()
            old_source.write_text("old official\n")
            old_patched.write_text("old patched\n")
            new_source.write_text("new official\n")
            (local_bin / "claude-official").symlink_to(old_source)

            def fake_patch(source: Path, output: Path) -> None:
                self.assertEqual(source, new_source)
                output.write_text("new patched\n")

            with (
                mock.patch("mockingbird_cli.RUNTIME", runtime),
                mock.patch("mockingbird_cli.Path.home", return_value=home),
                mock.patch("mockingbird_cli.initialize_runtime"),
                mock.patch("mockingbird_cli.patch_claude", side_effect=fake_patch),
            ):
                from mockingbird_cli import install_claude

                with redirect_stdout(StringIO()) as stdout:
                    install_claude(str(new_source))

            self.assertEqual(
                (local_bin / "claude-official").resolve(),
                new_source.resolve(),
            )
            self.assertEqual((local_bin / "claude").resolve(), launcher.resolve())
            self.assertIn(str(new_source.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"), launcher.read_text())
            self.assertFalse(old_patched.exists())
            self.assertIn("restart_required=true", stdout.getvalue())
            self.assertIn(
                "does not replace code already mapped into memory",
                stdout.getvalue(),
            )

    def test_installer_resolves_symlink_source_for_install_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            home = root / "home"
            runtime = root / "runtime"
            runtime.mkdir()
            local_bin = home / ".local" / "bin"
            local_bin.mkdir(parents=True)
            real_source = root / "versions" / VERSIONS["CLAUDE_CODE_VERSION"]
            real_source.parent.mkdir()
            real_source.write_text("official\n")
            source_link = root / "download" / "claude"
            source_link.parent.mkdir()
            source_link.symlink_to(real_source)
            expected_target = (
                real_source.parent
                / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
            )

            def fake_patch(source: Path, output: Path) -> None:
                self.assertEqual(source, real_source.resolve())
                self.assertEqual(output, expected_target)
                output.write_text("patched\n")

            with (
                mock.patch("mockingbird_cli.RUNTIME", runtime),
                mock.patch("mockingbird_cli.Path.home", return_value=home),
                mock.patch("mockingbird_cli.initialize_runtime"),
                mock.patch("mockingbird_cli.patch_claude", side_effect=fake_patch),
                mock.patch(
                    "mockingbird_cli.platform_contract",
                    return_value={"patched_sha256": "expected"},
                ),
                mock.patch(
                    "mockingbird_cli.sha256",
                    return_value="expected",
                ),
            ):
                from mockingbird_cli import install_claude, uninstall_claude

                install_claude(str(source_link))
                self.assertTrue(expected_target.is_file())
                uninstall_claude()

            self.assertFalse(expected_target.exists())
            self.assertFalse((local_bin / "claude").exists())
            self.assertFalse((local_bin / "claude-official").exists())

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
            official = (
                home
                / ".local"
                / "share"
                / "claude"
                / "versions"
                / VERSIONS["CLAUDE_CODE_VERSION"]
            )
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
        for model in ("gpt-5.6-luna", "gpt-5.6-sol"):
            self.assertEqual(template.count(f'name: "{model}"'), 2)
        self.assertEqual(template.count('name: "gpt-5.6-terra"'), 0)
        self.assertIn('    - "gpt-5.6-terra"', template)
        self.assertEqual(template.count('protocol: "codex"'), 2)
        self.assertEqual(template.count('protocol: "openai-response"'), 2)
        self.assertEqual(template.count('service_tier: "priority"'), 2)
        self.assertIn('    - "gpt-5.3-codex-spark"', template)
        self.assertNotIn('name: "gpt-5.3-codex-spark"', template)

    def test_model_routing_guidance_covers_the_curated_catalog(self) -> None:
        script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
        patcher = (
            ROOT / "claude" / f"patch_claude_{script_version}_selective.py"
        ).read_text()
        patcher += (
            ROOT / "claude" / f"patch_claude_{script_version}.py"
        ).read_text()
        readme = (ROOT / "README.md").read_text()
        self.assertIn('model:"gpt-5.6-luna",effort:"max"', patcher)
        self.assertIn('case"none":return"Off"', patcher)
        self.assertIn('none:"Off"', patcher)
        for model in ("gpt-5.6-luna", "gpt-5.6-sol", "grok-4.5"):
            self.assertIn(model, patcher)
            self.assertIn(model, readme)
        self.assertIn("Terra is excluded", readme)

    def test_release_has_no_runtime_credentials_or_binaries(self) -> None:
        forbidden = {
            ROOT / "config.yaml",
            ROOT / "client.env",
            ROOT / "auth",
            ROOT / f"claude-{VERSIONS['CLAUDE_CODE_VERSION']}",
            ROOT / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird",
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

    def test_tracked_release_has_no_secret_or_runtime_file_names(self) -> None:
        completed = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
        tracked = [
            Path(value.decode())
            for value in completed.stdout.split(b"\0")
            if value
        ]
        forbidden_names = {"client.env", "credentials.json", "oauth.json"}
        forbidden_suffixes = {".key", ".p12", ".pem", ".pfx"}
        for path in tracked:
            with self.subTest(path=path):
                self.assertNotIn(path.name, forbidden_names)
                self.assertNotIn(path.suffix.lower(), forbidden_suffixes)
                self.assertNotIn("auth", path.parts)

    def test_release_evidence_tracks_both_supported_artifacts(self) -> None:
        evidence = (ROOT / "RELEASE_EVIDENCE.md").read_text()
        self.assertIn(f"Mockingbird {VERSIONS['MOCKINGBIRD_VERSION']}", evidence)
        for key in (
            "CLAUDE_CODE_LINUX_X64_OFFICIAL_SHA256",
            "CLAUDE_CODE_LINUX_X64_PATCHED_SHA256",
            "CLAUDE_CODE_DARWIN_ARM64_OFFICIAL_SHA256",
            "CLAUDE_CODE_DARWIN_ARM64_PATCHED_SHA256",
        ):
            self.assertIn(VERSIONS[key], evidence)
        self.assertIn("GPT-5.6 Sol exact-response smoke", evidence)

    def test_public_repository_metadata_is_present(self) -> None:
        for name in ("LICENSE", "CONTRIBUTING.md", "SECURITY.md"):
            self.assertTrue((ROOT / name).is_file(), name)
        readme = (ROOT / "README.md").read_text()
        notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text()
        security = (ROOT / "SECURITY.md").read_text()
        self.assertIn("Use at your own risk", readme)
        self.assertIn("does not attempt to hide changes", readme)
        self.assertIn("does not attempt to evade detection", notices)
        self.assertIn(
            "does not automatically receive later upstream security",
            security.replace("\n", " "),
        )

    def test_public_version_and_support_matrix_match_the_release_contract(self) -> None:
        version = VERSIONS["CLAUDE_CODE_VERSION"]
        release = VERSIONS["MOCKINGBIRD_VERSION"]
        readme = (ROOT / "README.md").read_text()
        claude_readme = (ROOT / "claude" / "README.md").read_text()
        security = (ROOT / "SECURITY.md").read_text()
        notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text()

        self.assertIn(f"Mockingbird freezes Claude Code at {version}", readme)
        self.assertIn(f"| Linux | x86-64 | {version} |", readme)
        self.assertIn(f"| macOS | Apple Silicon (`arm64`) | {version} |", readme)
        self.assertIn(f"### {release} —", readme)
        self.assertIn(f"## {version} (current, Linux x86-64 and macOS arm64)", claude_readme)
        for key in (
            "CLAUDE_CODE_LINUX_X64_OFFICIAL_SHA256",
            "CLAUDE_CODE_LINUX_X64_PATCHED_SHA256",
            "CLAUDE_CODE_DARWIN_ARM64_OFFICIAL_SHA256",
            "CLAUDE_CODE_DARWIN_ARM64_PATCHED_SHA256",
        ):
            self.assertIn(VERSIONS[key], claude_readme)
        self.assertIn(f"Mockingbird pins Claude Code {version}", security)
        self.assertIn(f"installed official Claude Code {version} executable", notices)

    def test_cross_platform_release_certification_is_tracked(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "verify.yml").read_text()
        release_check = (ROOT / "bin" / "release-check").read_text()

        for platform_id in ("linux-x64", "darwin-arm64"):
            self.assertIn(f"platform: {platform_id}", workflow)
            self.assertIn(platform_id, release_check)
        self.assertIn("MOCKINGBIRD_REQUIRED_ARTIFACTS", workflow)
        self.assertIn(
            "MOCKINGBIRD_REQUIRED_ARTIFACTS=darwin-arm64,linux-x64",
            release_check,
        )
        self.assertIn("./bin/mockingbird verify --source", release_check)
        self.assertIn("./bin/mockingbird build", release_check)
        self.assertNotIn("actions/upload-artifact", workflow)

    def test_pins_and_patch_contract(self) -> None:
        versions = (ROOT / "versions.env").read_text()
        script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
        verifier = (
            ROOT / "claude" / f"verify_claude_{script_version}_selective.py"
        ).read_text()
        proxy_patch = (ROOT / "patches" / "custom-models.patch").read_text()
        for digest in (
            VERSIONS["CLAUDE_CODE_LINUX_X64_OFFICIAL_SHA256"],
            VERSIONS["CLAUDE_CODE_LINUX_X64_PATCHED_SHA256"],
            VERSIONS["CLAUDE_CODE_DARWIN_ARM64_OFFICIAL_SHA256"],
            VERSIONS["CLAUDE_CODE_DARWIN_ARM64_PATCHED_SHA256"],
        ):
            self.assertIn(digest, versions + verifier)
        patcher = (
            ROOT / "claude" / f"patch_claude_{script_version}_selective.py"
        ).read_text()
        client_patch = (
            ROOT / "claude" / f"patch_claude_{script_version}.py"
        ).read_text()
        self.assertIn('"linux-x86_64"', client_patch)
        self.assertIn('"darwin-arm64"', client_patch)
        self.assertIn(
            "'none' | 'low' | 'medium' | 'high' | 'xhigh' | 'max'",
            patcher,
        )
        binary_support = (ROOT / "claude" / "bun_executable.py").read_text()
        self.assertIn("__BUN", binary_support)
        self.assertIn("codesign", binary_support)
        self.assertIn('RCODESIGN_VERSION = "0.29.0"', binary_support)
        self.assertTrue((ROOT / "claude" / "macos-entitlements.plist").is_file())
        self.assertIn(
            f'claudeCodePinnedUserAgent = "claude-cli/{VERSIONS["CLAUDE_CODE_VERSION"]}"',
            proxy_patch,
        )
        self.assertIn("valid ad-hoc hardened runtime with required entitlements", verifier)
        self.assertIn("none_effort=disabled thinking for custom models", verifier)
        self.assertIn('case "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna":', proxy_patch)
        self.assertIn('defaultEffort = "medium"', proxy_patch)
        self.assertIn('result["auto_compact_window"] = maxInput - 4200', proxy_patch)
        self.assertIn("maxInput = 500000", proxy_patch)
        self.assertIn('result["auto_compact_window"] = 433000', proxy_patch)
        self.assertIn('bridgePinnedClaudeCodeCompaction', proxy_patch)
        self.assertIn('xaiCompactBaseURL', proxy_patch)
        self.assertIn('Claude response input_tokens = %d, want 20', proxy_patch)
        self.assertIn('Claude response output_tokens = %d, want 3', proxy_patch)
        self.assertIn('falling back to plaintext summary', proxy_patch)
        self.assertIn('/responses/compact', proxy_patch)
        self.assertIn("withMockingbirdNoneEffort", proxy_patch)
        self.assertIn('append([]string{"none"}, info.Thinking.Levels...)', proxy_patch)
        self.assertNotIn('case "gpt-5.6-sol":\n+\t\t\t\t\tdefaultEffort = "low"', proxy_patch)

    def test_agent_schema_accepts_raw_model_ids_on_both_supported_platforms(self) -> None:
        claude_dir = ROOT / "claude"
        sys.path.insert(0, str(claude_dir))
        try:
            script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
            patch_module = importlib.import_module(f"patch_claude_{script_version}")
            self.assertEqual(
                set(patch_module.PATCHES), {"darwin-arm64", "linux-x86_64"}
            )
            for platform_id, validator in (
                ("darwin-arm64", b"i"),
                ("linux-x86_64", b"i"),
            ):
                replacements = [replacement for _, replacement in patch_module.PATCHES[platform_id]]
                with self.subTest(platform=platform_id):
                    self.assertTrue(
                        any(
                            replacement.startswith(b"model:" + validator + b"().optional()")
                            for replacement in replacements
                        )
                    )
        finally:
            sys.modules.pop(f"patch_claude_{script_version}", None)
            sys.path.remove(str(claude_dir))

    def test_selective_patch_contract_has_2_1_259_semantic_anchors(self) -> None:
        claude_dir = ROOT / "claude"
        sys.path.insert(0, str(claude_dir))
        try:
            script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
            module_name = f"patch_claude_{script_version}_selective"
            patch_module = importlib.import_module(module_name)
            self.assertEqual(
                set(patch_module.base.PATCHES), {"darwin-arm64", "linux-x86_64"}
            )
            semantic_groups = {
                "gateway": (
                    b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
                    b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
                    b'X-CLIProxyAPI-Raw-Model-IDs',
                ),
                "capabilities": (
                    b"default_effort",
                    b"auto_compact_window",
                    b"max_input_tokens",
                ),
                "none effort": (
                    b'["none","low","medium","high","xhigh","max"]',
                    b'fn!=="none"',
                    b'case"none":return"Off"',
                ),
                "version marker": (b".VERSION}m (Claude Code)",),
            }
            for platform_id, patches in patch_module.base.PATCHES.items():
                self.assertEqual(len(patches), 43, platform_id)
                replacements = b"\n".join(replacement for _, replacement in patches)
                for group, anchors in semantic_groups.items():
                    for semantic_anchor in anchors:
                        with self.subTest(
                            platform=platform_id, group=group, anchor=semantic_anchor
                        ):
                            self.assertIn(semantic_anchor, replacements)
        finally:
            sys.modules.pop(module_name, None)
            sys.modules.pop(f"patch_claude_{script_version}", None)
            sys.path.remove(str(claude_dir))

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

    def test_extract_api_key_recovers_the_first_loopback_key(self) -> None:
        # Happy path: plain unquoted value under api-keys.
        self.assertEqual(
            extract_api_key("api-keys:\n  - loopback-secret\n"),
            "loopback-secret",
        )
        # Comment lines preceding the first entry are explicitly allowed.
        self.assertEqual(
            extract_api_key(
                "api-keys:\n"
                "  # the loopback auth token gates the proxy\n"
                "  # rotate via `mockingbird init`\n"
                "  - commented-secret\n"
            ),
            "commented-secret",
        )
        # Single- and double-quoted values are unwrapped.
        self.assertEqual(extract_api_key("api-keys:\n  - 'single-quoted'\n"), "single-quoted")
        self.assertEqual(extract_api_key('api-keys:\n  - "double-quoted"\n'), "double-quoted")
        # Only the first entry is recovered when several are present.
        self.assertEqual(
            extract_api_key("api-keys:\n  - first-key\n  - second-key\n"),
            "first-key",
        )
        # The block need not be at the top of the document.
        self.assertEqual(
            extract_api_key("server:\n  host: 127.0.0.1\napi-keys:\n  - later-key\n"),
            "later-key",
        )

    def test_extract_api_key_raises_when_absent(self) -> None:
        for config in ("", "server:\n  host: 127.0.0.1\n", "api-keys:\n"):
            with self.subTest(config=config):
                with self.assertRaisesRegex(ValueError, "could not find the first api-keys entry"):
                    extract_api_key(config)

    def test_generated_launcher_target_parses_only_well_formed_exec_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            good = root / "good"
            good.write_text('#!/bin/sh\nset -eu\nexec /opt/claude/2.1-mockingbird "$@"\n')
            self.assertEqual(
                generated_launcher_target(good),
                Path("/opt/claude/2.1-mockingbird"),
            )

            # A quoted path with spaces still yields a single target.
            spaced = root / "spaced"
            spaced.write_text('#!/bin/sh\nexec "/opt/my claude/bin" "$@"\n')
            self.assertEqual(generated_launcher_target(spaced), Path("/opt/my claude/bin"))

            # Extra args between exec target and "$@" break the exact-3-field shape.
            extra = root / "extra"
            extra.write_text('#!/bin/sh\nexec /opt/claude/bin --flag "$@"\n')
            self.assertIsNone(generated_launcher_target(extra))

            # No exec line at all.
            none = root / "none"
            none.write_text('#!/bin/sh\necho hello\n')
            self.assertIsNone(generated_launcher_target(none))

            # An exec line that does not forward "$@" is not a generated launcher.
            no_args = root / "no_args"
            no_args.write_text('#!/bin/sh\nexec /opt/claude/bin\n')
            self.assertIsNone(generated_launcher_target(no_args))

            # A missing (non-file) launcher returns None.
            self.assertIsNone(generated_launcher_target(root / "does-not-exist"))

    def _run_verify_live_catalog(self, catalog: list[dict[str, object]]) -> str:
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({"data": catalog}).encode()

        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            (runtime / "config.yaml").write_text("api-keys:\n  - loopback-secret\n")
            with (
                mock.patch("mockingbird_cli.RUNTIME", runtime),
                mock.patch(
                    "mockingbird_cli.urllib.request.urlopen",
                    return_value=response,
                ),
                redirect_stdout(StringIO()) as stdout,
            ):
                verify_live_catalog()
            return stdout.getvalue()

    @staticmethod
    def _valid_catalog() -> list[dict[str, object]]:
        gpt = [
            {
                "id": model_id,
                "max_input_tokens": 272000,
                "max_tokens": 128000,
                "default_effort": "medium",
                "auto_compact_window": 272000 - 4200,
            }
            for model_id in ("gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra")
        ]
        grok = {
            "id": "grok-4.5",
            "max_input_tokens": 500000,
            "max_tokens": 65536,
            "default_effort": "high",
            "auto_compact_window": 433000,
        }
        return [*gpt, grok]

    def test_verify_live_catalog_accepts_the_exact_four_model_catalog(self) -> None:
        output = self._run_verify_live_catalog(self._valid_catalog())
        self.assertIn("live_catalog=ok", output)

    def test_verify_live_catalog_rejects_wrong_catalog_membership(self) -> None:
        # Missing a required model.
        missing = [item for item in self._valid_catalog() if item["id"] != "grok-4.5"]
        with self.assertRaisesRegex(ValueError, "unexpected live custom-model catalog"):
            self._run_verify_live_catalog(missing)

        # An extra, unexpected model.
        extra = self._valid_catalog()
        extra.append(
            {
                "id": "gpt-5.6-nova",
                "max_input_tokens": 272000,
                "max_tokens": 128000,
                "default_effort": "medium",
                "auto_compact_window": 272000 - 4200,
            }
        )
        with self.assertRaisesRegex(ValueError, "unexpected live custom-model catalog"):
            self._run_verify_live_catalog(extra)

    def test_verify_live_catalog_rejects_out_of_range_context(self) -> None:
        catalog = self._valid_catalog()
        for item in catalog:
            if item["id"] == "gpt-5.6-sol":
                item["max_input_tokens"] = 300000
                item["auto_compact_window"] = 300000 - 4200
        with self.assertRaisesRegex(ValueError, "unexpected gpt-5.6-sol context limit"):
            self._run_verify_live_catalog(catalog)

    def test_verify_live_catalog_rejects_wrong_auto_compact_window(self) -> None:
        # GPT models pin auto_compact_window to max_input - 4200.
        gpt_catalog = self._valid_catalog()
        for item in gpt_catalog:
            if item["id"] == "gpt-5.6-terra":
                item["auto_compact_window"] = item["max_input_tokens"]
        with self.assertRaisesRegex(ValueError, "unexpected gpt-5.6-terra runtime metadata"):
            self._run_verify_live_catalog(gpt_catalog)

        # grok-4.5 pins auto_compact_window to the fixed 433000.
        grok_catalog = self._valid_catalog()
        for item in grok_catalog:
            if item["id"] == "grok-4.5":
                item["auto_compact_window"] = 500000
        with self.assertRaisesRegex(ValueError, "unexpected grok-4.5 runtime metadata"):
            self._run_verify_live_catalog(grok_catalog)

    def test_verify_live_catalog_requires_config_present(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch("mockingbird_cli.RUNTIME", Path(temporary)):
                with self.assertRaisesRegex(ValueError, "config.yaml is missing"):
                    verify_live_catalog()


if __name__ == "__main__":
    unittest.main()
