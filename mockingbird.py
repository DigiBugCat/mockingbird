#!/usr/bin/env -S uv run --script --quiet
# /// script
# requires-python = ">=3.11"
# dependencies = ["aviary-sdk"]
#
# [tool.uv.sources]
# aviary-sdk = { path = "../../lib/aviary-sdk" }
# ///
"""Aviary diagnostics door for Mockingbird's local model gateway."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from aviary_sdk import Bird

from mockingbird_cli import PROXY_URL, RUNTIME, VERSIONS, proxy_health


DIR = Path(__file__).resolve().parent
VERSION = "0.1.2"

CUSTOM_MODELS = {
    "gpt-5.6-luna": {
        "provider": "codex",
        "description": "Bounded, repeatable, high-volume extraction, classification, transformation, and structured summaries.",
        "effort": ["low", "medium", "high", "xhigh", "max"],
        "default_effort": "medium",
        "service_tier": "priority",
    },
    "gpt-5.6-terra": {
        "provider": "codex",
        "description": "Pragmatic everyday coding, debugging, and tool use; the default GPT delegation tier.",
        "effort": ["low", "medium", "high", "xhigh", "max"],
        "default_effort": "medium",
        "service_tier": "priority",
    },
    "gpt-5.6-sol": {
        "provider": "codex",
        "description": "Complex or ambiguous high-value work, deep research, difficult code changes, and polished results.",
        "effort": ["low", "medium", "high", "xhigh", "max"],
        "default_effort": "medium",
        "service_tier": "priority",
    },
    "grok-4.5": {
        "provider": "xai",
        "description": "Fast, token-efficient multi-step engineering and agentic tool use; verify factual claims with sources or tools.",
        "effort": ["low", "medium", "high"],
        "default_effort": "high",
        "service_tier": "provider default",
    },
}


def container_state() -> str:
    try:
        result = subprocess.run(
            ["docker", "inspect", "--format", "{{.State.Status}}", "cliproxyapi"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"unavailable: {error}"
    return result.stdout.strip() if result.returncode == 0 else "not found"


BIRD = Bird.from_toml(str(DIR / "bird.toml"), version=VERSION, root=os.environ.get("AVIARY_ROOT"))


@BIRD.tool()
def guide() -> dict:
    """Explain Mockingbird's routing and lifecycle boundaries."""
    return {
        "native_path": "Claude models, Anthropic login, claude.ai connectors, and account features stay on Claude Code's first-party transport.",
        "custom_path": "Raw GPT/Grok IDs use the dedicated loopback CLIProxy transport and its Codex/xAI OAuth credentials.",
        "model_selection": "Use /model for the main session or any configured model ID in an agent model field. Explore inherits a custom parent.",
        "lifecycle": "./bin/mockingbird {init,build,up,down,status,auth,install-claude,verify}",
        "state": str(RUNTIME),
        "source_is_stateless": True,
    }


@BIRD.tool()
def models() -> dict:
    """Return Mockingbird's curated model and effort policy."""
    return {
        "custom": CUSTOM_MODELS,
        "native_aliases": ["haiku", "sonnet", "opus", "fable"],
        "effort_is_selectable_per_request": True,
        "gpt_priority_is_independent_of_effort": True,
    }


@BIRD.tool()
def status() -> dict:
    """Inspect the local gateway without exposing credentials."""
    return {
        "version": VERSION,
        "claude_code": VERSIONS["CLAUDE_CODE_VERSION"],
        "cliproxyapi": {
            "version": VERSIONS["CLIPROXY_VERSION"],
            "commit": VERSIONS["CLIPROXY_COMMIT"],
            "url": PROXY_URL,
            "container": container_state(),
            "health": proxy_health(),
        },
        "runtime": {
            "path": str(RUNTIME),
            "config_present": (RUNTIME / "config.yaml").is_file(),
            "auth_directory_present": (RUNTIME / "auth").is_dir(),
        },
    }


if __name__ == "__main__":
    BIRD.serve()
