#!/usr/bin/env python3
"""Verify the final isolated selective-routing Claude Code 2.1.207 artifact."""

import hashlib
import mmap
import struct
import sys

import patch_claude_2_1_207 as base


EXPECTED = "0e831e65aae5fb1ad734395ab7f22d8c1e84ce081a344c1f2129ce1cb92865c3"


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
        b'...!r&&MGl()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"}',
        b"anthropicAuthEnabled:F&&yv()",
        b"h_h(p,cn(),F)",
        b"baseURL:F?_s().BASE_API_URL:process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b'i.length===1&&i[0].kind==="server"&&i[0].name==="duck-agents"',
        b'function ktg(e){if(xn()!=="firstParty"||!/^claude/.test(e))return!1;',
        b"a.data.data.filter((d)=>d.id)",
        b"model:E.string()",
    ):
        if marker not in source:
            raise ValueError(f"missing patched source marker: {marker!r}")
    if bytecode != (0, 0):
        raise ValueError(f"entry bytecode span={bytecode}, expected=(0, 0)")

print("sha256=" + actual)
print("native_transport=unchanged first-party URL and stored login")
print("custom_transport=isolated custom URL and token")
print("gateway_discovery=isolated custom URL and token with raw IDs")
print("claude_ai_connectors=first-party environment preserved")
print("entry_bytecode_span=0,0")
