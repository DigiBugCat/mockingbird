#!/usr/bin/env python3
"""Verify final selective-routing Claude Code 2.1.219 artifacts."""

from __future__ import annotations

import mmap
import plistlib
import struct
import subprocess
import sys
from pathlib import Path

from bun_executable import entry_module, executable_kind, sha256, verify_macos_signature


EXPECTED = {
    "linux-x86_64": "19edf6c0389647484e94b9b1ef7f12ca67a0c6d210b80bad4c1ad813272fd865",
    "darwin-arm64": "06edbe98bbc42efd6f64cc333ec027aa17fcf257a231af9a394d7f550077cbfc",
}

EXPECTED_ENTITLEMENTS = {
    "com.apple.security.automation.apple-events": True,
    "com.apple.security.cs.allow-jit": True,
    "com.apple.security.cs.allow-unsigned-executable-memory": True,
    "com.apple.security.cs.disable-library-validation": True,
    "com.apple.security.device.audio-input": True,
}


path = Path(sys.argv[1])
with path.open("rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
    kind = executable_kind(data)
    actual = sha256(path)
    if actual != EXPECTED[kind]:
        raise ValueError(f"patched {kind} sha256={actual}, expected={EXPECTED[kind]}")
    source_start, source_length, record = entry_module(data, kind)
    source = data[source_start : source_start + source_length]
    if kind == "linux-x86_64":
        history_marker = b"Rr=KMd(dn.toReversed(),new Set)"
        provider_marker = b'function vhy(e){if(Hn()!=="firstParty"||!/^claude/.test(e))return!1;'
        agent_model_marker = b"model:v.string()"
        restricted_agent_model_marker = b'model:v.enum(["sonnet","opus","haiku","fable"])'
        capability_schema_marker = (
            b"rZc=Se(()=>v.object({id:v.string(),max_input_tokens:v.number().optional(),"
            b"max_tokens:v.number().optional(),default_effort:v.string().optional(),"
            b"auto_compact_window:v.number().optional()}).strip())"
        )
        foreign_capability_schema_marker = b"lZc=Se(()=>E.object({id:E.string(),max_input_tokens:"
    else:
        history_marker = b"Dr=rMd(dn.toReversed(),new Set)"
        provider_marker = b'function Rh_(e){if(xn()!=="firstParty"||!/^claude/.test(e))return!1;'
        agent_model_marker = b"model:E.string()"
        restricted_agent_model_marker = b'model:E.enum(["sonnet","opus","haiku","fable"])'
        capability_schema_marker = (
            b"lZc=Se(()=>E.object({id:E.string(),max_input_tokens:E.number().optional(),"
            b"max_tokens:E.number().optional(),default_effort:E.string().optional(),"
            b"auto_compact_window:E.number().optional()}).strip())"
        )
        foreign_capability_schema_marker = b"rZc=Se(()=>v.object({id:v.string(),max_input_tokens:"
    markers = (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
        b'F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r)',
        b'id:"claude-opus-5",family:"opus",display_name:"Opus 5"',
        (
            b'fallback_3p:"claude-opus-4-8",context:{window:1e6,native_1m:!0,'
            b"supports_1m_beta:!0,supports_1m_suffix:!0},"
            b"max_output_tokens:{default:64000,upper:128000}"
        ),
        b'aliases:{opus:{default:"claude-opus-5"',
        b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        b'&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"}',
        b"anthropicAuthEnabled:F&&",
        b"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b'process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1"',
        provider_marker,
        b"Claude Haiku 4.5 < Sonnet 5 < Opus 5 < Fable 5; GPT-5.6 Luna < Terra < Sol",
        b"Fast, token-efficient multi-step engineering/agentic tools: Grok 4.5; verify facts",
        b"a.data.data.filter((d)=>d.id)",
        agent_model_marker,
        capability_schema_marker,
        b"auto_compact_window:",
        b'configured:o,source:u?"model-default":"auto"',
        b"?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
        history_marker,
    )
    for marker in markers:
        if marker not in source:
            raise ValueError(f"missing patched source marker: {marker!r}")
    if restricted_agent_model_marker in source:
        raise ValueError("restricted built-in model enum remains in patched agent schema")
    if foreign_capability_schema_marker in source:
        raise ValueError(f"foreign platform capability schema present: {foreign_capability_schema_marker!r}")
    bytecode = struct.unpack_from("<II", data, record + 24)
    if bytecode != (0, 0):
        raise ValueError(f"entry bytecode span={bytecode}, expected=(0, 0)")
    if b"t=o?Math.min(t,r):r" in source:
        raise ValueError("custom max output tokens must remain a cap, not a per-request default")
    if b'i[0].kind==="server"&&i[0].name===' in source:
        raise ValueError("patched source must not contain a channel-specific allowlist")

if kind == "darwin-arm64":
    verify_macos_signature(path)
    result = subprocess.run(
        ["codesign", "-d", "--entitlements", ":-", str(path)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    entitlements = plistlib.loads(result.stdout)
    if entitlements != EXPECTED_ENTITLEMENTS:
        raise ValueError(f"unexpected macOS entitlements: {entitlements!r}")

print(f"kind={kind}")
print(f"sha256={actual}")
print("native_transport=unchanged first-party URL and stored login")
print("custom_transport=isolated custom URL and token")
print("gateway_discovery=isolated custom URL and token with raw IDs")
print("claude_ai_connectors=first-party environment preserved")
print("entry_bytecode_span=0,0")
if kind == "darwin-arm64":
    print("codesign=valid ad-hoc hardened runtime with required entitlements")
