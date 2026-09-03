#!/usr/bin/env python3
"""Repeatable lifecycle for Mockingbird's proxy and patched Claude launcher."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import secrets
import shlex
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def default_runtime(home: Path | None = None) -> Path:
    state_home = os.environ.get("XDG_STATE_HOME")
    if state_home:
        return Path(state_home).expanduser() / "mockingbird"
    return (home or Path.home()) / ".local" / "state" / "mockingbird"


RUNTIME = Path(os.environ.get("MOCKINGBIRD_RUNTIME", str(default_runtime()))).expanduser()
PROXY_URL = os.environ.get("MOCKINGBIRD_PROXY_URL", "http://127.0.0.1:8317")
ACTIVE_WAS_ABSENT_MARKER = ".claude-active-was-absent"
OFFICIAL_LINK_CREATED_MARKER = ".claude-official-link-created"
DOCTOR_EGRESS_HOSTS = ("chatgpt.com", "api.x.ai")
DOCTOR_TCP_TIMEOUT_SECONDS = 8
DOCTOR_DOCKER_TIMEOUT_SECONDS = 20


class DoctorError(RuntimeError):
    """A bounded Mockingbird runtime diagnostic failed."""


def legacy_runtime(home: Path | None = None) -> Path:
    return (home or Path.home()) / "aviary" / "runtime" / "cliproxyapi"


def migrate_legacy_runtime(runtime: Path | None = None, legacy: Path | None = None) -> bool:
    destination = runtime or RUNTIME
    source = legacy or legacy_runtime()
    if destination.exists() or destination.is_symlink() or not source.is_dir():
        return False
    if not (source / "config.yaml").is_file() or not (source / "client.env").is_file():
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    source.replace(destination)
    print(f"migrated_runtime={source} -> {destination}")
    return True


def load_versions() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "versions.env").read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator or not key or not value:
            raise ValueError(f"invalid versions.env line: {raw!r}")
        values[key] = value
    required = {
        "MOCKINGBIRD_VERSION",
        "CLIPROXY_COMMIT",
        "CLIPROXY_VERSION",
        "CLIPROXY_BUILD_DATE",
        "CLIPROXY_IMAGE",
        "CLAUDE_CODE_VERSION",
        "CLAUDE_CODE_LINUX_X64_OFFICIAL_SHA256",
        "CLAUDE_CODE_LINUX_X64_PATCHED_SHA256",
        "CLAUDE_CODE_DARWIN_ARM64_OFFICIAL_SHA256",
        "CLAUDE_CODE_DARWIN_ARM64_PATCHED_SHA256",
    }
    missing = sorted(required - values.keys())
    if missing:
        raise ValueError(f"versions.env missing: {', '.join(missing)}")
    return values


VERSIONS = load_versions()


def platform_contract(system: str | None = None, machine: str | None = None) -> dict[str, str]:
    """Return the exact Claude patch contract for the current native platform."""
    system_name = (system or platform.system()).lower()
    machine_name = (machine or platform.machine()).lower()
    if system_name == "linux" and machine_name in {"x86_64", "amd64"}:
        platform_id = "linux-x64"
        prefix = "CLAUDE_CODE_LINUX_X64"
    elif system_name == "darwin" and machine_name in {"arm64", "aarch64"}:
        platform_id = "darwin-arm64"
        prefix = "CLAUDE_CODE_DARWIN_ARM64"
    else:
        raise RuntimeError(
            f"unsupported platform: system={system or platform.system()!r}, "
            f"machine={machine or platform.machine()!r}; supported: linux-x64, darwin-arm64"
        )
    script_version = VERSIONS["CLAUDE_CODE_VERSION"].replace(".", "_")
    return {
        "id": platform_id,
        "official_sha256": VERSIONS[f"{prefix}_OFFICIAL_SHA256"],
        "patched_sha256": VERSIONS[f"{prefix}_PATCHED_SHA256"],
        "patcher": f"patch_claude_{script_version}_selective.py",
        "verifier": f"verify_claude_{script_version}_selective.py",
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write(path: Path, content: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary_path = Path(temporary)
    try:
        with os.fdopen(descriptor, "w") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary_path, mode)
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def extract_api_key(config: str) -> str:
    match = re.search(
        r"(?ms)^api-keys:\s*\n(?:\s*#.*\n)*\s*-\s*['\"]?([^'\"\s#]+)",
        config,
    )
    if not match:
        raise ValueError(f"could not find the first api-keys entry in {RUNTIME / 'config.yaml'}")
    return match.group(1)


def initialize_runtime() -> str:
    migrate_legacy_runtime()
    RUNTIME.mkdir(parents=True, exist_ok=True)
    os.chmod(RUNTIME, 0o700)
    auth = RUNTIME / "auth"
    auth.mkdir(parents=True, exist_ok=True)
    os.chmod(auth, 0o700)

    config_path = RUNTIME / "config.yaml"
    template = (ROOT / "config" / "config.yaml.template").read_text()
    if template.count("__MOCKINGBIRD_API_KEY__") != 1:
        raise ValueError("config template must contain exactly one API-key placeholder")
    api_key = extract_api_key(config_path.read_text()) if config_path.exists() else secrets.token_urlsafe(32)
    config = template.replace("__MOCKINGBIRD_API_KEY__", api_key)
    atomic_write(config_path, config, 0o600)

    client_path = RUNTIME / "client.env"
    trust_local_channels = os.environ.get("MOCKINGBIRD_TRUST_LOCAL_DEVELOPMENT_CHANNELS") == "1"
    if client_path.is_file():
        trust_local_channels = trust_local_channels or any(
            line.strip() == "CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1"
            for line in client_path.read_text().splitlines()
        )
    launcher_environment_lines = [
        f"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL={shlex.quote(PROXY_URL)}",
        f"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN={shlex.quote(api_key)}",
        "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY=1",
        "DISABLE_UPDATES=1",
    ]
    if trust_local_channels:
        launcher_environment_lines.append("CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1")
    launcher_environment = "\n".join((*launcher_environment_lines, ""))
    atomic_write(client_path, launcher_environment, 0o600)
    return api_key


def compose_environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(VERSIONS)
    environment["MOCKINGBIRD_RUNTIME"] = str(RUNTIME.resolve())
    environment["MOCKINGBIRD_UID"] = str(os.getuid())
    environment["MOCKINGBIRD_GID"] = str(os.getgid())
    return environment


def compose(
    *arguments: str,
    check: bool = True,
    timeout: float | None = None,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", "compose", "--project-directory", str(ROOT), "-f", str(ROOT / "compose.yaml"), *arguments],
        cwd=ROOT,
        env=compose_environment(),
        check=check,
        text=True,
        timeout=timeout,
        capture_output=capture_output,
    )


def patch_claude(source: Path, output: Path) -> None:
    if source.resolve() == output.resolve():
        raise ValueError(f"refusing to overwrite Claude input in place: {source}")
    contract = platform_contract()
    expected = contract["official_sha256"]
    actual = sha256(source)
    if actual != expected:
        raise ValueError(f"refusing unknown Claude input: sha256={actual}, expected={expected}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.name}.mockingbird.tmp.{os.getpid()}")
    temporary.unlink(missing_ok=True)
    try:
        subprocess.run(
            [sys.executable, str(ROOT / "claude" / contract["patcher"]), str(source), str(temporary)],
            cwd=ROOT / "claude",
            check=True,
        )
        subprocess.run(
            [sys.executable, str(ROOT / "claude" / contract["verifier"]), str(temporary)],
            cwd=ROOT / "claude",
            check=True,
        )
        patched = sha256(temporary)
        if patched != contract["patched_sha256"]:
            raise ValueError(f"unexpected patched Claude output: sha256={patched}")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def default_official_binary(home: Path) -> Path:
    version = VERSIONS["CLAUDE_CODE_VERSION"]
    return home / ".local" / "share" / "claude" / "versions" / version


def installed_official_binary(home: Path) -> Path:
    official_link = home / ".local" / "bin" / "claude-official"
    if official_link.is_symlink():
        return official_link.resolve()
    return default_official_binary(home)


def generated_launcher_target(launcher: Path) -> Path | None:
    if not launcher.is_file():
        return None
    for line in launcher.read_text().splitlines():
        if not line.startswith("exec ") or not line.endswith(' "$@"'):
            continue
        fields = shlex.split(line)
        if len(fields) == 3 and fields[0] == "exec" and fields[2] == "$@":
            return Path(fields[1])
    return None


def install_claude(source_argument: str | None) -> None:
    initialize_runtime()
    home = Path.home()
    source = (
        Path(source_argument).expanduser()
        if source_argument
        else installed_official_binary(home)
    ).resolve()
    target = source.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
    local_bin = home / ".local" / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    launcher = local_bin / "claude-mockingbird"
    official_link = local_bin / "claude-official"
    active_link = local_bin / "claude"
    backup = local_bin / "claude.pre-mockingbird"

    active_is_ours = active_link.is_symlink() and active_link.resolve() == launcher.resolve()
    official_link_owned = (RUNTIME / OFFICIAL_LINK_CREATED_MARKER).is_file()
    previous_official = (
        official_link.resolve()
        if official_link.is_symlink() and official_link.resolve().is_file()
        else None
    )
    previous_target = generated_launcher_target(launcher) if active_is_ours else None
    update_official_link = False
    if official_link.exists() or official_link.is_symlink():
        if not official_link.is_symlink():
            raise FileExistsError(f"refusing to replace unexpected {official_link}")
        if official_link.resolve() != source.resolve():
            if not official_link_owned or not active_is_ours:
                raise FileExistsError(f"refusing to replace unexpected {official_link}")
            update_official_link = True
    if (active_link.exists() or active_link.is_symlink()) and not active_is_ours:
        if backup.exists() or backup.is_symlink():
            raise FileExistsError(
                f"refusing to replace {active_link}: backup already exists at {backup}"
            )

    patch_claude(source, target)
    launcher_content = f'''#!/bin/sh
set -eu
umask 077
RUNTIME="${{MOCKINGBIRD_RUNTIME:-{RUNTIME}}}"
if [ ! -r "$RUNTIME/client.env" ]; then
  echo "Mockingbird is not initialized: $RUNTIME/client.env is missing" >&2
  exit 1
fi
set -a
. "$RUNTIME/client.env"
set +a
exec {shlex.quote(str(target))} "$@"
'''
    atomic_write(launcher, launcher_content, 0o700)

    if not official_link.exists() and not official_link.is_symlink():
        atomic_write(RUNTIME / OFFICIAL_LINK_CREATED_MARKER, "", 0o600)
        update_official_link = True
    if update_official_link:
        temporary_official = local_bin / ".claude-official.mockingbird.tmp"
        temporary_official.unlink(missing_ok=True)
        temporary_official.symlink_to(source)
        os.replace(temporary_official, official_link)

    if not active_is_ours:
        if active_link.exists() or active_link.is_symlink():
            active_link.replace(backup)
        else:
            atomic_write(RUNTIME / ACTIVE_WAS_ABSENT_MARKER, "", 0o600)
        temporary_active = local_bin / ".claude.mockingbird.tmp"
        temporary_active.unlink(missing_ok=True)
        temporary_active.symlink_to(launcher.name)
        os.replace(temporary_active, active_link)

    if (
        active_link.is_symlink()
        and active_link.resolve() == launcher.resolve()
        and official_link_owned
        and previous_official is not None
        and previous_target is not None
        and previous_target != target
        and previous_target.name.endswith("-mockingbird")
        and previous_target.parent == previous_official.parent
        and previous_target.is_file()
    ):
        previous_target.unlink()

    # Capability metadata is derived and may contain defaults from the previous
    # proxy image. A new Claude process will repopulate it from the current image.
    (home / ".claude" / "cache" / "model-capabilities.json").unlink(missing_ok=True)

    print(f"installed={target}")
    print(f"launcher={active_link} -> {launcher.name}")
    print(f"official={official_link} -> {source}")
    print(
        "restart_required=true "
        "(exit and relaunch every running Claude process; atomic installation "
        "does not replace code already mapped into memory)"
    )


def uninstall_claude() -> None:
    home = Path.home()
    local_bin = home / ".local" / "bin"
    launcher = local_bin / "claude-mockingbird"
    official_link = local_bin / "claude-official"
    active_link = local_bin / "claude"
    backup = local_bin / "claude.pre-mockingbird"

    if not active_link.is_symlink() or active_link.resolve() != launcher.resolve():
        raise FileNotFoundError(f"refusing to alter non-Mockingbird launcher: {active_link}")

    active_was_absent = (RUNTIME / ACTIVE_WAS_ABSENT_MARKER).is_file()
    official_link_created = (RUNTIME / OFFICIAL_LINK_CREATED_MARKER).is_file()
    if backup.exists() or backup.is_symlink():
        os.replace(backup, active_link)
        restored = str(active_link)
    elif active_was_absent:
        active_link.unlink()
        restored = "absent"
    else:
        if not official_link.is_symlink() or not official_link.resolve().is_file():
            raise FileNotFoundError(f"cannot restore Claude: {official_link} is missing or invalid")
        temporary_active = local_bin / ".claude.mockingbird.uninstall.tmp"
        temporary_active.unlink(missing_ok=True)
        temporary_active.symlink_to(official_link.name)
        os.replace(temporary_active, active_link)
        restored = f"{active_link} -> {official_link.name}"

    launcher.unlink(missing_ok=True)
    official = installed_official_binary(home)
    patched = official.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
    patched_removed = False
    if patched.is_file() and sha256(patched) == platform_contract()["patched_sha256"]:
        patched.unlink()
        patched_removed = True
    if official_link_created and official_link.is_symlink() and official_link.resolve() == official.resolve():
        official_link.unlink()
    (RUNTIME / ACTIVE_WAS_ABSENT_MARKER).unlink(missing_ok=True)
    (RUNTIME / OFFICIAL_LINK_CREATED_MARKER).unlink(missing_ok=True)
    (home / ".claude" / "cache" / "model-capabilities.json").unlink(missing_ok=True)

    print(f"restored={restored}")
    print(f"patched_removed={str(patched_removed).lower()}")


def proxy_health() -> dict[str, object]:
    try:
        parsed = urllib.parse.urlsplit(PROXY_URL)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return {"ok": False, "error": "invalid or credential-bearing proxy URL"}
        health_url = f"{PROXY_URL.rstrip('/')}/healthz"
    except ValueError:
        return {"ok": False, "error": "invalid or credential-bearing proxy URL"}

    try:
        with urllib.request.urlopen(health_url, timeout=2) as response:
            body = response.read(512).decode("utf-8", "replace")
            try:
                payload = json.loads(body)
            except (json.JSONDecodeError, TypeError):
                return {
                    "ok": False,
                    "status": response.status,
                    "error": "invalid proxy health response",
                }
            healthy = response.status == 200 and isinstance(payload, dict) and payload.get("status") == "ok"
            if not healthy:
                return {
                    "ok": False,
                    "status": response.status,
                    "error": "proxy health status is not ok",
                }
            return {"ok": True, "status": response.status, "body": body}
    except urllib.error.HTTPError as error:
        return {"ok": False, "status": error.code, "error": f"HTTP {error.code}"}
    except (OSError, urllib.error.URLError, ValueError):
        return {"ok": False, "error": "proxy health request failed"}


def doctor() -> None:
    """Check local proxy liveness and container egress without provider requests."""
    issues: list[str] = []
    health = proxy_health()
    if health.get("ok"):
        print(f"local_proxy=ok status={health.get('status', 'unknown')}")
    else:
        detail = health.get("error")
        if detail is None and "status" in health:
            detail = f"HTTP {health['status']}"
        print(f"local_proxy=failed error={detail or 'unknown'}")
        issues.append("local proxy is not healthy")

    probe_script = f"""\
set -u
failed=0
for host in "$@"; do
    if /usr/bin/timeout {DOCTOR_TCP_TIMEOUT_SECONDS}s /bin/bash -ec 'exec 3<>"/dev/tcp/${{1}}/443"' mockingbird-doctor "$host"; then
        printf 'egress=%s:443 ok\\n' "$host"
    else
        code=$?
        printf 'egress=%s:443 failed exit=%s\\n' "$host" "$code" >&2
        failed=1
    fi
done
exit "$failed"
"""
    try:
        result = compose(
            "exec",
            "-T",
            "cliproxyapi",
            "/bin/bash",
            "-c",
            probe_script,
            "mockingbird-doctor",
            *DOCTOR_EGRESS_HOSTS,
            check=False,
            timeout=DOCTOR_DOCKER_TIMEOUT_SECONDS,
            capture_output=True,
        )
    except subprocess.TimeoutExpired:
        issues.append(
            f"Docker egress probe timed out after {DOCTOR_DOCKER_TIMEOUT_SECONDS}s; "
            "the Docker daemon may be unresponsive"
        )
    except OSError as error:
        issues.append(f"Docker egress probe could not start: {error}")
    else:
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
        if result.returncode != 0:
            issues.append(f"Docker egress probe exited with status {result.returncode}")

    if issues:
        raise DoctorError("; ".join(issues))
    print("doctor=ok (no credentials read; no HTTP or provider inference requests made)")


def verify_live_catalog() -> None:
    config_path = RUNTIME / "config.yaml"
    if not config_path.is_file():
        raise ValueError(f"live proxy is reachable but {config_path} is missing")
    api_key = extract_api_key(config_path.read_text())
    request = urllib.request.Request(
        f"{PROXY_URL}/v1/models?limit=1000",
        headers={
            "Authorization": f"Bearer {api_key}",
            "X-CLIProxyAPI-Raw-Model-IDs": "true",
            "User-Agent": f"claude-cli/{VERSIONS['CLAUDE_CODE_VERSION']}",
        },
    )
    with urllib.request.urlopen(request, timeout=3) as response:
        data = json.load(response)
    actual = {
        item["id"]: (
            item.get("max_input_tokens"),
            item.get("max_tokens"),
            item.get("default_effort"),
            item.get("auto_compact_window"),
        )
        for item in data.get("data", [])
    }
    expected_ids = {"gpt-5.6-luna", "gpt-5.6-sol", "grok-4.5"}
    if set(actual) != expected_ids:
        raise ValueError(f"unexpected live custom-model catalog: {actual!r}")
    for model_id in ("gpt-5.6-luna", "gpt-5.6-sol"):
        max_input, max_output, default_effort, auto_compact = actual[model_id]
        if max_input != 500000:
            raise ValueError(f"unexpected {model_id} context limit: {max_input!r}")
        if (max_output, default_effort, auto_compact) != (128000, "medium", max_input - 4200):
            raise ValueError(f"unexpected {model_id} runtime metadata: {actual[model_id]!r}")
    if actual["grok-4.5"] != (500000, 65536, "high", 433000):
        raise ValueError(f"unexpected grok-4.5 runtime metadata: {actual['grok-4.5']!r}")
    print("live_catalog=ok (500k GPT context; Terra disabled; three exact models; no inference requests made)")


def status() -> None:
    home = Path.home()
    contract = platform_contract()
    official = installed_official_binary(home)
    patched = official.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
    state: dict[str, object] = {
        "mockingbird": VERSIONS["MOCKINGBIRD_VERSION"],
        "runtime": str(RUNTIME),
        "runtime_initialized": (RUNTIME / "config.yaml").is_file() and (RUNTIME / "client.env").is_file(),
        "auth_entries": len(list((RUNTIME / "auth").glob("*.json"))) if (RUNTIME / "auth").is_dir() else 0,
        "proxy": {"url": PROXY_URL, "health": proxy_health()},
        "claude": {
            "platform": contract["id"],
            "version": VERSIONS["CLAUDE_CODE_VERSION"],
            "official_present": official.is_file(),
            "official_hash_ok": official.is_file() and sha256(official) == contract["official_sha256"],
            "patched_present": patched.is_file(),
            "patched_hash_ok": patched.is_file() and sha256(patched) == contract["patched_sha256"],
        },
        "cliproxy": {
            "version": VERSIONS["CLIPROXY_VERSION"],
            "commit": VERSIONS["CLIPROXY_COMMIT"],
            "image": VERSIONS["CLIPROXY_IMAGE"],
        },
    }
    print(json.dumps(state, indent=2, sort_keys=True))
    compose("ps", check=False)


def verify(source_argument: str | None = None, require_source: bool = False) -> None:
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-p", "test_*.py"],
        cwd=ROOT,
        check=True,
    )
    compose("config", "--quiet")

    source = (
        Path(source_argument).expanduser()
        if source_argument
        else installed_official_binary(Path.home())
    )
    if source.is_file():
        with tempfile.TemporaryDirectory(prefix="mockingbird-claude-") as temporary:
            patch_claude(source, Path(temporary) / "claude")
    elif require_source:
        raise FileNotFoundError(f"required official Claude input is absent at {source}")
    else:
        print(f"claude_patch=skipped (official input absent at {source})")
    if proxy_health().get("ok"):
        verify_live_catalog()
    else:
        print("live_catalog=skipped (proxy not running)")
    print("verify=ok (no provider requests made)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="mockingbird")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init", help="create or repair secret runtime state")
    subparsers.add_parser("build", help="build the pinned CLIProxy image and run its Go tests")
    subparsers.add_parser("up", help="start the loopback proxy")
    subparsers.add_parser("down", help="stop the loopback proxy")
    subparsers.add_parser("restart", help="restart the loopback proxy")
    subparsers.add_parser("logs", help="follow proxy logs")
    subparsers.add_parser("status", help="show a secret-free local status report")
    subparsers.add_parser("doctor", help="check local health and bounded no-secret container egress")
    verify_parser = subparsers.add_parser("verify", help="run all no-cost release checks")
    verify_parser.add_argument(
        "--source",
        help="patch and verify this official Claude executable instead of the installed input",
    )
    verify_parser.add_argument(
        "--require-source",
        action="store_true",
        help="fail instead of skipping when the selected official Claude input is absent",
    )

    auth_parser = subparsers.add_parser("auth", help="authenticate a custom-model provider")
    auth_parser.add_argument("provider", choices=("codex", "xai"))

    patch_parser = subparsers.add_parser("patch-claude", help="build and verify a local patched Claude executable")
    patch_parser.add_argument("source", nargs="?")
    patch_parser.add_argument("output", nargs="?")

    install_parser = subparsers.add_parser("install-claude", help="patch Claude and install secret-free launchers")
    install_parser.add_argument("source", nargs="?")
    subparsers.add_parser("uninstall-claude", help="restore the pre-Mockingbird Claude launcher")

    arguments = parser.parse_args()
    if arguments.command == "init":
        initialize_runtime()
        print(f"runtime={RUNTIME}")
    elif arguments.command == "build":
        compose("build")
    elif arguments.command == "up":
        initialize_runtime()
        compose("up", "-d")
    elif arguments.command == "down":
        compose("down")
    elif arguments.command == "restart":
        compose("restart")
    elif arguments.command == "logs":
        compose("logs", "--tail", "100", "-f")
    elif arguments.command == "status":
        status()
    elif arguments.command == "doctor":
        try:
            doctor()
        except DoctorError as error:
            print(f"doctor=failed ({error})", file=sys.stderr)
            raise SystemExit(1) from error
    elif arguments.command == "verify":
        verify(arguments.source, arguments.require_source)
    elif arguments.command == "auth":
        initialize_runtime()
        flag = "--codex-device-login" if arguments.provider == "codex" else "--xai-login"
        command = ["run", "--rm", "--no-deps", "cliproxyapi", "--config", "/config/config.yaml", flag]
        if arguments.provider == "xai":
            command.append("--no-browser")
        compose(*command)
    elif arguments.command == "patch-claude":
        home = Path.home()
        source = Path(arguments.source).expanduser() if arguments.source else installed_official_binary(home)
        output = (
            Path(arguments.output).expanduser()
            if arguments.output
            else source.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
        )
        patch_claude(source, output)
    elif arguments.command == "install-claude":
        install_claude(arguments.source)
    elif arguments.command == "uninstall-claude":
        uninstall_claude()


if __name__ == "__main__":
    main()
