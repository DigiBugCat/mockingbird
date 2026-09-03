#!/usr/bin/env python3
"""Verify a supported selective-routing Claude Code 2.1.259 artifact."""

from __future__ import annotations

import mmap
import plistlib
import struct
import subprocess
import sys
from pathlib import Path

from bun_executable import executable_kind, module_records, sha256, verify_macos_signature


EXPECTED = {
    "darwin-arm64": "017a1d509561cfb949e2af8defa5aad84badf69333e83a1341ad97c3b6533e09",
    "linux-x86_64": "ccb2f2aac65be9b220af53d05466bc9902708d5ff11b4418f521844218011234",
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
    if kind not in EXPECTED:
        raise ValueError(f"2.1.259 verifier does not support {kind!r}")
    actual = sha256(path)
    if actual != EXPECTED[kind]:
        raise ValueError(f"patched {kind} sha256={actual}, expected={EXPECTED[kind]}")

    modules, entry_id = module_records(data, kind)
    sources = [bytes(data[start : start + length]) for _, start, length, _ in modules]
    combined = b"\n".join(sources)
    common_markers = (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
        b'"X-CLIProxyAPI-Raw-Model-IDs":"true"',
        b'model:"gpt-5.6-luna",effort:"max"',
        b"auto_compact_window",
        b"max_input_tokens",
        b"default_effort",
        b"effort_levels",
        b'case"none":return"Off"',
        b'fn!=="none"',
    )
    for marker in common_markers:
        if marker not in combined:
            raise ValueError(f"missing patched source marker: {marker!r}")

    modified_markers = (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b'"X-CLIProxyAPI-Raw-Model-IDs":"true"',
        b'model:"gpt-5.6-luna",effort:"max"',
        b'case"none":return"Off"',
        b"??yL(e[0])",
        b"??zL(e[0])",
        b"globalThis.__mbc",
    )

    entry_source = sources[entry_id]
    version_marker = b".VERSION}m (Claude Code)"
    if version_marker not in entry_source:
        raise ValueError("patched version marker is absent from the entry module")

    modified_modules = 0
    for index, (_, _, _, record) in enumerate(modules):
        source = sources[index]
        if any(marker in source for marker in modified_markers) or version_marker in source:
            bytecode = struct.unpack_from("<II", data, record + 24)
            if bytecode != (0, 0):
                raise ValueError(f"patched module {index} bytecode span={bytecode}, expected=(0, 0)")
            modified_modules += 1
    if modified_modules < 4:
        raise ValueError(f"only {modified_modules} patched modules were detected")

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
print("explore_agent=gpt-5.6-luna max")
print("none_effort=disabled thinking for custom models")
print(f"patched_modules={modified_modules}")
if kind == "darwin-arm64":
    print("codesign=valid ad-hoc hardened runtime with required entitlements")
else:
    print("elf=unsigned native Linux executable")
