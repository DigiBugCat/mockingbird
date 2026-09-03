#!/usr/bin/env python3
"""Verify the transport-only selective-routing Claude Code 2.1.223 artifact.

Linux-x86_64 only, and scoped to the transport + capability-metadata + version
patches that this release ships. The `none` effort level is not part of this
build, so none of its markers are checked here.
"""

from __future__ import annotations

import mmap
import struct
import sys
from pathlib import Path

from bun_executable import entry_module, executable_kind, sha256


EXPECTED = {
    "linux-x86_64": "0ab3aa53f62cab44ae771cf4587b78dc987648874e6a86c0f2806edada113986",
}


path = Path(sys.argv[1])
with path.open("rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
    kind = executable_kind(data)
    if kind not in EXPECTED:
        raise ValueError(f"2.1.223 verifier supports linux-x86_64 only, got {kind!r}")
    actual = sha256(path)
    if actual != EXPECTED[kind]:
        raise ValueError(f"patched {kind} sha256={actual}, expected={EXPECTED[kind]}")
    source_start, source_length, record = entry_module(data, kind)
    source = data[source_start : source_start + source_length]

    markers = (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
        b"F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r)",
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
        b'function q3y(e){if(Mn()!=="firstParty"||!/^claude/.test(e))return!1;',
        b'baseURL:F?(process.env.ANTHROPIC_BASE_URL||Zs().BASE_API_URL):',
        b'.VERSION}m (Claude Code)${Vse()}`,"-v, --version"',
        b'.VERSION}m (Claude Code)${Vse()}`),t.length===2',
        b"model:w.string()",
        (
            b"xKp=ve(()=>w.object({id:w.string(),max_input_tokens:w.number().optional(),"
            b"max_tokens:w.number().optional(),default_effort:w.string().optional(),"
            b"auto_compact_window:w.number().optional()}).strip())"
        ),
        b"auto_compact_window:",
        b'configured:o,source:u?"model-default":"auto"',
        b"?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
        b"a.data.data.filter((d)=>d.id)",
    )
    for marker in markers:
        if marker not in source:
            raise ValueError(f"missing patched source marker: {marker!r}")

    if b'model:w.enum(["sonnet","opus","haiku","fable"])' in source:
        raise ValueError("restricted built-in model enum remains in patched agent schema")
    if b"t=o?Math.min(t,r):r" in source:
        raise ValueError("custom max output tokens must remain a cap, not a per-request default")
    if b'i[0].kind==="server"&&i[0].name===' in source:
        raise ValueError("patched source must not contain a channel-specific allowlist")

    bytecode = struct.unpack_from("<II", data, record + 24)
    if bytecode != (0, 0):
        raise ValueError(f"entry bytecode span={bytecode}, expected=(0, 0)")

print(f"kind={kind}")
print(f"sha256={actual}")
print("native_transport=unchanged first-party URL and stored login")
print("custom_transport=isolated custom URL and token")
print("gateway_discovery=isolated custom URL and token with raw IDs")
print("claude_ai_connectors=first-party environment preserved")
print("entry_bytecode_span=0,0")
print("effort_none=not included in this build")
