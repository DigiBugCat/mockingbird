#!/usr/bin/env python3
"""Verify the final isolated selective-routing Claude Code 2.1.208 artifact."""

import hashlib
import mmap
import struct
import sys

import patch_claude_2_1_208 as base


EXPECTED = "822da12e0305f4b6ae200806c9c79dda10150facda615b823e42fc789368540b"


path = sys.argv[1]
actual = hashlib.sha256(open(path, "rb").read()).hexdigest()
if actual != EXPECTED:
    raise ValueError(f"patched sha256={actual}, expected={EXPECTED}")
with open(path, "rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
    section, _ = base.find_elf_section(data, b".bun")
    payload = section + 8
    length = struct.unpack_from("<Q", data, section)[0]
    offsets = payload + length - len(base.TRAILER) - base.OFFSETS.size
    _, modules, _, entry, _, _, _ = base.OFFSETS.unpack_from(data, offsets)
    record = payload + modules + entry * base.MODULE_SIZE
    contents, size = struct.unpack_from("<II", data, record + 8)
    bytecode = struct.unpack_from("<II", data, record + 24)
    source = data[payload + contents : payload + contents + size]
    for marker in (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
        b'F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r)',
        b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        b'...!r&&f9l()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"}',
        b"anthropicAuthEnabled:F&&yv()",
        b"u0h(p,dn(),F)",
        b"baseURL:F?bs().BASE_API_URL:process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b'process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1"',
        b'function Bbg(e){if(An()!=="firstParty"||!/^claude/.test(e))return!1;',
        b"Claude Haiku 4.5 < Sonnet 5 < Opus 4.8 < Fable 5; GPT-5.6 Luna < Terra < Sol",
        b"Fast, token-efficient multi-step engineering/agentic tools: Grok 4.5; verify facts",
        b"a.data.data.filter((d)=>d.id)",
        b"model:E.string()",
        b"auto_compact_window:A.number().optional()",
        b"u=DEc(e)?.auto_compact_window",
        b'return{window:o,configured:o,source:u?"model-default":"auto"}',
        b"let s=DEc(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
        b"kt,It=[],lr,Ur=0",
        b"Ur=zxu(It.toReversed(),new Set)",
    ):
        if marker not in source:
            raise ValueError(f"missing patched source marker: {marker!r}")
    if bytecode != (0, 0):
        raise ValueError(f"entry bytecode span={bytecode}, expected=(0, 0)")
    if b"t=o?Math.min(t,r):r" in source:
        raise ValueError("custom max output tokens must remain a cap, not a per-request default")
    if b'i[0].kind==="server"&&i[0].name===' in source:
        raise ValueError("patched source must not contain a channel-specific allowlist")

print("sha256=" + actual)
print("native_transport=unchanged first-party URL and stored login")
print("custom_transport=isolated custom URL and token")
print("gateway_discovery=isolated custom URL and token with raw IDs")
print("claude_ai_connectors=first-party environment preserved")
print("entry_bytecode_span=0,0")
