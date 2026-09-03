#!/usr/bin/env python3
"""Verify final selective-routing Claude Code 2.1.220 artifacts."""

from __future__ import annotations

import mmap
import plistlib
import struct
import subprocess
import sys
from pathlib import Path

from bun_executable import entry_module, executable_kind, sha256, verify_macos_signature


EXPECTED = {
    "linux-x86_64": "f9815732bd85b92c8dfa19e99aaab4cde9768c7c02902d5eb9c4a175a0fe396a",
    "darwin-arm64": "351f89f1a449517e345d471f64851fb698d5b90cfe76cead180eb633bc79eee1",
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
        history_marker = b"Rr=ZMd(dn.toReversed(),new Set)"
        wrong_history_marker = b"Rr=KMd(dn.toReversed(),new Set)"
        provider_marker = b'function khy(e){if(Hn()!=="firstParty"||!/^claude/.test(e))return!1;'
        effort_levels_marker = b'EL=["none","low","medium","high","xhigh","max"]'
        effort_apply_marker = b'function YO_(e,t,r,n,o){if(!OI(o)||e==="none"){delete t.effort;return}'
        thinking_marker = b'Kn=r.type!=="disabled"&&!bn&&U!=="none",'
        disabled_thinking_marker = (
            b'else if((r.type==="disabled"||U==="none")&&Hn()==="firstParty"&&!bn&&SWi(u)&&'
        )
        rejects_disabled_marker = (
            b'if(M$(t,"rejects_disabled_thinking"))return!0;'
            b'return t.startsWith("claude-")&&dj(ny(e))'
        )
        unsupported_none_marker = (
            b'Tr=Pn.includes(cW);if(U==="none"&&RQt(u))'
            b'throw Error("None effort is not supported by this model.");let St='
        )
        capability_filter_marker = (
            b'function V1e(e){return EL.filter((t)=>!(RQt(e)&&t==="none")&&tqe(t,e))'
        )
        metadata_filter_marker = (
            b'supportedEffortLevels:EL.filter((l)=>{'
            b'if(l==="none"&&RQt(n)||l==="max"&&!eqe(n))return!1;'
        )
        slider_filter_marker = (
            b"function P3b(e,a=0){let t=Math.min(Math.max(e,1),WHa.length-a),"
            b"r=WHa.slice(a,t+a),n=R3b.slice(a,t+a-1),o=qHa(r,n).map((x)=>x+1);"
        )
        effort_slider_marker = (
            b'I3b=[1,10,19,29,39,49],R3b=[5,5,5,5,6],WHa=['
            b'{value:"none",label:"none"},{value:"low"'
        )
        effort_slider_width_marker = b"k3b=51,"
        version_flag_marker = b'.VERSION}m (Claude Code)${Pne()}`,"-v, --version"'
        version_banner_marker = b'.VERSION}m (Claude Code)${Pne()}`),t.length===2'
        agent_model_marker = b"model:v.string()"
        restricted_agent_model_marker = b'model:v.enum(["sonnet","opus","haiku","fable"])'
        capability_schema_marker = (
            b"aZc=Se(()=>v.object({id:v.string(),max_input_tokens:v.number().optional(),"
            b"max_tokens:v.number().optional(),default_effort:v.string().optional(),"
            b"auto_compact_window:v.number().optional()}).strip())"
        )
        foreign_capability_schema_marker = b"fZc=Se(()=>E.object({id:E.string(),max_input_tokens:"
    else:
        history_marker = b"Dr=aMd(dn.toReversed(),new Set)"
        wrong_history_marker = b"Dr=rMd(dn.toReversed(),new Set)"
        provider_marker = b'function Ph_(e){if(xn()!=="firstParty"||!/^claude/.test(e))return!1;'
        effort_levels_marker = b'vO=["none","low","medium","high","xhigh","max"]'
        effort_apply_marker = b'function n1y(e,t,r,n,o){if(!FI(o)||e==="none"){delete t.effort;return}'
        thinking_marker = b'Kn=r.type!=="disabled"&&!bn&&U!=="none",'
        disabled_thinking_marker = (
            b'else if((r.type==="disabled"||U==="none")&&xn()==="firstParty"&&!bn&&Eqi(u)&&'
        )
        rejects_disabled_marker = (
            b'if(LN(t,"rejects_disabled_thinking"))return!0;'
            b'return t.startsWith("claude-")&&p9(n_(e))'
        )
        unsupported_none_marker = (
            b'Cr=Hn.includes(dq);if(U==="none"&&xQt(u))'
            b'throw Error("None effort is not supported by this model.");let St='
        )
        capability_filter_marker = (
            b'function V1e(e){return vO.filter((t)=>!(xQt(e)&&t==="none")&&r8e(t,e))'
        )
        metadata_filter_marker = (
            b'supportedEffortLevels:vO.filter((l)=>{'
            b'if(l==="none"&&xQt(n)||l==="max"&&!t8e(n))return!1;'
        )
        slider_filter_marker = (
            b"function j4b(e,a=0){let t=Math.min(Math.max(e,1),$xa.length-a),"
            b"r=$xa.slice(a,t+a),n=$4b.slice(a,t+a-1),o=Uxa(r,n).map((x)=>x+1);"
        )
        effort_slider_marker = (
            b'B4b=[1,10,19,29,39,49],$4b=[5,5,5,5,6],$xa=['
            b'{value:"none",label:"none"},{value:"low"'
        )
        effort_slider_width_marker = b"N4b=51,"
        version_flag_marker = b'.VERSION}m (Claude Code)${Bne()}`,"-v, --version"'
        version_banner_marker = b'.VERSION}m (Claude Code)${Bne()}`),t.length===2'
        agent_model_marker = b"model:E.string()"
        restricted_agent_model_marker = b'model:E.enum(["sonnet","opus","haiku","fable"])'
        capability_schema_marker = (
            b"fZc=Se(()=>E.object({id:E.string(),max_input_tokens:E.number().optional(),"
            b"max_tokens:E.number().optional(),default_effort:E.string().optional(),"
            b"auto_compact_window:E.number().optional()}).strip())"
        )
        foreign_capability_schema_marker = b"aZc=Se(()=>v.object({id:v.string(),max_input_tokens:"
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
        effort_levels_marker,
        effort_apply_marker,
        thinking_marker,
        disabled_thinking_marker,
        rejects_disabled_marker,
        unsupported_none_marker,
        capability_filter_marker,
        metadata_filter_marker,
        slider_filter_marker,
        effort_slider_marker,
        effort_slider_width_marker,
        version_flag_marker,
        version_banner_marker,
        b'case"none":return"Off";case"low":return"Quick";case"medium":return"Balanced"',
        b'={none:"Off",low:"Quick",medium:"Balanced",high:"Thorough",',
        (
            b"opts.effort overrides the reasoning effort for this agent call "
            b"('none' | 'low' | 'medium' | 'high' | 'xhigh' | 'max')"
        ),
        b"Claude H4.5<S5<O5<F5;GPT Luna<Terra<Sol;Grok4.5 fast;verify.",
        b"IDs:gpt-5.6-luna,gpt-5.6-terra,gpt-5.6-sol,grok-4.5",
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
    if wrong_history_marker in source:
        raise ValueError(
            "workflow usage accounting still calls the model-name threshold helper"
        )
    effort_enum = b'["none","low","medium","high","xhigh","max"]'
    if source.count(effort_enum) != 8:
        raise ValueError(
            f"expected eight first-class none effort enums, found {source.count(effort_enum)}"
        )
    if b'["low","medium","high","xhigh","max"]' in source:
        raise ValueError("stale effort schema without none remains in patched source")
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
