#!/usr/bin/env python3
"""Verify a supported selective-routing Claude Code 2.1.226 artifact."""

from __future__ import annotations

import mmap
import plistlib
import struct
import subprocess
import sys
from pathlib import Path

from bun_executable import entry_module, executable_kind, sha256, verify_macos_signature


EXPECTED = {
    "darwin-arm64": "ae3502590d66fe59db3f6193caa8fb0d8ea6a37bd32ed5434365bf3421f3cdd7",
    "linux-x86_64": "b3956d726cd3a167b8d27553cbc79f54f7e1c62a2bea50dfa8eefcd29f558f9e",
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
        raise ValueError(f"2.1.226 verifier does not support {kind!r}")
    actual = sha256(path)
    if actual != EXPECTED[kind]:
        raise ValueError(f"patched {kind} sha256={actual}, expected={EXPECTED[kind]}")
    source_start, source_length, record = entry_module(data, kind)
    source = data[source_start : source_start + source_length]

    common_markers = (
        b"CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b"CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN",
        b'let o={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        b'&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"}',
        b"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        b'di=r.type!=="disabled"&&!ii&&B!=="none",',
        b'case"none":return"Off";',
        b"opts.effort overrides the reasoning effort for this agent call ('none' | 'low'",
        b"Claude H4.5<S5<O5<F5;GPT Luna<Terra<Sol;Grok4.5 fast;verify.",
        b"IDs:gpt-5.6-luna,gpt-5.6-terra,gpt-5.6-sol,grok-4.5",
        b"l.data.data.filter((p)=>p.id)",
    )
    platform_markers = {
        "darwin-arm64": (
            b'F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r)',
            b"anthropicAuthEnabled:F&&pT()",
            b'function Ghy(e){if(Kn()!=="firstParty"||!/^claude/.test(e))return!1;',
            b'model:N().optional().describe(`Model.',
            b"qmf=ve(()=>Se({id:N(),max_input_tokens:at().optional(),max_tokens:at().optional(),default_effort:N().optional(),auto_compact_window:at().optional()}).strip())",
            b"Gmf(e)?.max_input_tokens",
            b"Gmf(e)?.auto_compact_window",
            b"Gmf(e)?.default_effort",
            b"Gmf(e)?.max_tokens",
            b'PM=["none","low","medium","high","xhigh","max"]',
            b'function BGb(e,t,r,n,o){if(!jI(o)||e==="none"){delete t.effort;return}',
            b'if(B==="none"&&Xpr(u))throw Error("None effort is not supported by this model.")',
            b'else if((r.type==="disabled"||B==="none")&&Kn()==="firstParty"',
            b'function a3e(e){return PM.filter((t)=>!(Xpr(e)&&t==="none")',
            b'KCT=[1,10,19,29,39,49],YCT=[5,5,5,5,6],hul=[{value:"none",label:"none"}',
            b"GCT=51,",
            b'OUb={none:"Off",low:"Quick"',
            b'.VERSION}m (Claude Code)${Ule()}`,"-v, --version"',
            b'.VERSION}m (Claude Code)${Ule()}`),t.length===2',
        ),
        "linux-x86_64": (
            b'F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r)',
            b"anthropicAuthEnabled:F&&pv()",
            b'function Bh_(e){if(Kn()!=="firstParty"||!/^claude/.test(e))return!1;',
            b'model:$().optional().describe(`Model.',
            b"Omf=Ee(()=>Se({id:$(),max_input_tokens:at().optional(),max_tokens:at().optional(),default_effort:$().optional(),auto_compact_window:at().optional()}).strip())",
            b"Bmf(e)?.max_input_tokens",
            b"Bmf(e)?.auto_compact_window",
            b"Bmf(e)?.default_effort",
            b"Bmf(e)?.max_tokens",
            b'HM=["none","low","medium","high","xhigh","max"]',
            b'function RVb(e,t,r,n,o){if(!zH(o)||e==="none"){delete t.effort;return}',
            b'if(B==="none"&&efr(u))throw Error("None effort is not supported by this model.")',
            b'else if((r.type==="disabled"||B==="none")&&Kn()==="firstParty"',
            b'function sje(e){return HM.filter((t)=>!(efr(e)&&t==="none")',
            b'NTv=[1,10,19,29,39,49],FTv=[5,5,5,5,6],bul=[{value:"none",label:"none"}',
            b"OTv=51,",
            b'wUb={none:"Off",low:"Quick"',
            b'.VERSION}m (Claude Code)${Ole()}`,"-v, --version"',
            b'.VERSION}m (Claude Code)${Ole()}`),t.length===2',
        ),
    }
    markers = common_markers + platform_markers[kind]
    for marker in markers:
        if marker not in source:
            raise ValueError(f"missing patched source marker: {marker!r}")

    effort_enum = b'["none","low","medium","high","xhigh","max"]'
    if source.count(effort_enum) != 8:
        raise ValueError(f"expected eight first-class none effort enums, found {source.count(effort_enum)}")
    if b'["low","medium","high","xhigh","max"]' in source:
        raise ValueError("stale effort schema without none remains in patched source")
    restricted_model_enum = (
        b'model:Nr(["sonnet","opus","haiku","fable"])'
        if kind == "darwin-arm64"
        else b'model:$r(["sonnet","opus","haiku","fable"])'
    )
    if restricted_model_enum in source:
        raise ValueError("restricted built-in model enum remains in patched agent schema")
    bytecode = struct.unpack_from("<II", data, record + 24)
    if bytecode != (0, 0):
        raise ValueError(f"entry bytecode span={bytecode}, expected=(0, 0)")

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
print("none_effort=explicit disabled thinking with capability guard")
print("entry_bytecode_span=0,0")
if kind == "darwin-arm64":
    print("codesign=valid ad-hoc hardened runtime with required entitlements")
else:
    print("elf=unsigned native Linux executable")
