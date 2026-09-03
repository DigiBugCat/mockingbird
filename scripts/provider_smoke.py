#!/usr/bin/env python3
"""Run one explicitly authorized, no-retry GPT none-effort smoke request."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mockingbird_cli import (  # noqa: E402
    RUNTIME,
    VERSIONS,
    installed_official_binary,
    platform_contract,
    sha256,
)


MODEL = "gpt-5.6-sol"
MARKER = "MOCKINGBIRD_SOL_OK"
PROMPT = f"Reply with exactly {MARKER} and nothing else."
TIMEOUT_SECONDS = 180
LINUX_SMOKE_IMAGE = (
    "ubuntu:24.04@sha256:"
    "4fbb8e6a8395de5a7550b33509421a2bafbc0aab6c06ba2cef9ebffbc7092d90"
)
CLIENT_ENV_KEYS = {
    "CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
    "CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
    "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY",
    "CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS",
    "DISABLE_UPDATES",
}
HOST_ENV_KEYS = {
    "HOME",
    "LANG",
    "LC_ALL",
    "PATH",
    "SSL_CERT_DIR",
    "SSL_CERT_FILE",
    "TMPDIR",
}


def validate_payload(payload: object) -> None:
    if not isinstance(payload, dict):
        raise ValueError("Claude smoke output must be a JSON object")
    if payload.get("result") != MARKER:
        raise ValueError("Claude smoke output did not contain the exact result marker")
    model_usage = payload.get("modelUsage")
    if not isinstance(model_usage, dict) or MODEL not in model_usage:
        raise ValueError(f"Claude smoke output did not report {MODEL} model usage")
    usage = model_usage[MODEL]
    if not isinstance(usage, dict):
        raise ValueError(f"Claude smoke output reported invalid {MODEL} model usage")
    token_counts = (usage.get("inputTokens"), usage.get("outputTokens"))
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in token_counts
    ) or sum(token_counts) <= 0:
        raise ValueError(f"Claude smoke output reported non-positive {MODEL} token usage")


def load_client_environment(path: Path) -> dict[str, str]:
    environment = {
        key: os.environ[key]
        for key in HOST_ENV_KEYS
        if key in os.environ
    }
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = shlex.split(line)
        if len(fields) != 1:
            raise ValueError(f"invalid client environment line for {line.partition('=')[0]!r}")
        key, separator, value = fields[0].partition("=")
        if not separator or key not in CLIENT_ENV_KEYS:
            raise ValueError(f"unexpected client environment key {key!r}")
        environment[key] = value
    return environment


def main() -> None:
    parser = argparse.ArgumentParser()
    target = parser.add_mutually_exclusive_group()
    target.add_argument(
        "--artifact",
        type=Path,
        help="path to the current platform's patched Claude artifact",
    )
    target.add_argument(
        "--docker-linux-artifact",
        type=Path,
        help="run this patched Linux x86-64 artifact in an ephemeral amd64 container",
    )
    arguments = parser.parse_args()

    if os.environ.get("MOCKINGBIRD_ALLOW_PROVIDER_SMOKE") != "1":
        raise SystemExit(
            "provider smoke is disabled; set MOCKINGBIRD_ALLOW_PROVIDER_SMOKE=1 "
            "to authorize one subscription-using request"
        )
    claude_arguments = [
        "-p",
        "--model",
        MODEL,
        "--effort",
        "none",
        "--output-format",
        "json",
        PROMPT,
    ]
    if arguments.docker_linux_artifact:
        client_env = RUNTIME / "client.env"
        if not arguments.docker_linux_artifact.is_file():
            raise SystemExit(
                f"Linux smoke artifact is absent at {arguments.docker_linux_artifact}"
            )
        if not client_env.is_file():
            raise SystemExit(f"Mockingbird client environment is absent at {client_env}")
        expected = VERSIONS["CLAUDE_CODE_LINUX_X64_PATCHED_SHA256"]
        actual = sha256(arguments.docker_linux_artifact)
        if actual != expected:
            raise SystemExit(
                f"refusing unpinned Linux smoke artifact: sha256={actual}, expected={expected}"
            )
        command = [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--platform",
            "linux/amd64",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=128",
            "--memory=512m",
            f"--user={os.getuid()}:{os.getgid()}",
            "--tmpfs=/tmp:rw,nosuid,nodev,size=128m",
            "--add-host",
            "host.docker.internal:host-gateway",
            "-v",
            f"{arguments.docker_linux_artifact}:/claude:ro",
            "-v",
            f"{client_env}:/client.env:ro",
            "-e",
            "HOME=/tmp/home",
            LINUX_SMOKE_IMAGE,
            "/bin/bash",
            "-c",
            (
                'mkdir -p "$HOME"; set -a; . /client.env; set +a; '
                "export CLAUDE_CODE_CUSTOM_MODEL_BASE_URL="
                'http://host.docker.internal:8317; exec /claude "$@"'
            ),
            "mockingbird-linux-smoke",
            *claude_arguments,
        ]
    else:
        contract = platform_contract()
        official = installed_official_binary(Path.home())
        artifact = arguments.artifact or (
            official.parent / f"{VERSIONS['CLAUDE_CODE_VERSION']}-mockingbird"
        )
        if not artifact.is_file():
            raise SystemExit(f"patched Claude artifact is absent at {artifact}")
        actual = sha256(artifact)
        if actual != contract["patched_sha256"]:
            raise SystemExit(
                f"refusing unpinned {contract['id']} smoke artifact: "
                f"sha256={actual}, expected={contract['patched_sha256']}"
            )
        client_env = RUNTIME / "client.env"
        if not client_env.is_file():
            raise SystemExit(f"Mockingbird client environment is absent at {client_env}")
        command = [str(artifact), *claude_arguments]

    try:
        completed = subprocess.run(
            command,
            env=None if arguments.docker_linux_artifact else load_client_environment(client_env),
            check=False,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as error:
        raise SystemExit(
            f"provider smoke timed out after {TIMEOUT_SECONDS}s; no retry was attempted"
        ) from error

    if completed.returncode != 0:
        raise SystemExit(
            f"provider smoke failed with exit status {completed.returncode}; "
            "raw provider output was not printed and no retry was attempted"
        )
    try:
        payload = json.loads(completed.stdout)
        validate_payload(payload)
    except (json.JSONDecodeError, ValueError) as error:
        raise SystemExit(
            f"provider smoke returned an invalid result: {error}; "
            "raw provider output was not printed"
        ) from error

    print(
        f"provider_smoke=ok model={MODEL} effort=none result={MARKER} "
        f"timeout={TIMEOUT_SECONDS}s retries=0"
    )


if __name__ == "__main__":
    main()
