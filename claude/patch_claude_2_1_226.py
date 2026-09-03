#!/usr/bin/env python3
"""Patch Claude Code 2.1.226's platform-specific embedded Bun module graph."""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256, sign_macos


OFFICIAL_SHA256 = {
    "darwin-arm64": "013a1cf17df5ff1dcc189d5d6fd3fdd5f097ddc3cd41aa9992e99805574febbe",
    "linux-x86_64": "4e9bec1177ce9690e8bd988b710ac24105e70da428dd094c5adcbbe786a55555",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind not in OFFICIAL_SHA256:
        raise ValueError(f"2.1.226 patcher does not support {kind!r}")

    old_efforts = b'["low","medium","high","xhigh","max"]'
    new_efforts = b'["none","low","medium","high","xhigh","max"]'

    if kind == "linux-x86_64":
        # The Linux build has a separately minified module graph. These are
        # independently derived ELF anchors; sharing only release semantics
        # with the Darwin tuple keeps each platform fail-closed.
        return (
            (
                b"l.data.data.filter((p)=>/(claude|anthropic)/i.test(p.id))",
                b"l.data.data.filter((p)=>p.id)",
            ),
            (
                b'model:$r(["sonnet","opus","haiku","fable"]).optional().describe(`Optional model override for this agent.',
                b'model:$().optional().describe(`Optional model override for this agent.',
            ),
            (b"Optional model override for this agent.", b"Model."),
            (
                b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
                b"Agents: .claude/agents/ or ~/.claude/agents/.",
            ),
            (b"function Fmf(){return!1}", b"function Fmf(){return!0}"),
            (
                b"async function Umf(e){if(!Fmf())return;if(va())return;try",
                b"async function Umf(e){if(!Fmf())return;try",
            ),
            (
                b"async function bpu(e){if(!gpu())return;if(va())return;try",
                b"async function bpu(e){if(!gpu())return;try",
            ),
            (
                b"Omf=Ee(()=>Se({id:$(),max_input_tokens:at().optional(),max_tokens:at().optional()}).strip())",
                b"Omf=Ee(()=>Se({id:$(),max_input_tokens:at().optional(),max_tokens:at().optional(),default_effort:$().optional(),auto_compact_window:at().optional()}).strip())",
            ),
            (
                b"function qmf(e,t){if(wS(e))return 1e6;if(t?.includes(uW.header)&&fW(e))return 1e6;if(B$(e))return 1e6;let r=Zti(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;",
                b'function qmf(e,t){if(wS(e)&&wo(e).startsWith("claude-"))return 1e6;let r=Bmf(e)?.max_input_tokens;if(r>0)return r;if(t?.includes(uW.header)&&fW(e))return 1e6;if(B$(e))return 1e6;r=Zti(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;',
            ),
            (
                b'function sXe(e){return Bv(wo(e))?.default_effort??"high"}',
                b'function sXe(e){return Bmf(e)?.default_effort??Bv(wo(e))?.default_effort??"high"}',
            ),
            (
                b"function M3(e,t,r=u0()){let n=wo(e),o=hT(e,r);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
                b"function M3(e,t,r=u0()){let n=wo(e),o=hT(e,r),Za=Bmf(e)?.auto_compact_window;if(Za)o=Math.min(o,Za);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
            ),
            (
                b'let a=i.replacesDefault?void 0:Ri_(n);if(a!==void 0)return{window:Math.min(o,a),configured:a,source:"model-default"};if(jI()',
                b'let a=i.replacesDefault?void 0:Ri_(n);if(a!==void 0)return{window:Math.min(o,a),configured:a,source:"model-default"};if(Za)return{window:o,configured:o,source:"model-default"};if(jI()',
            ),
            (
                b"let s=Bmf(e);if(s?.max_tokens&&s.max_tokens>=4096)r=s.max_tokens,t=Math.min(t,r)",
                b"let s=Bmf(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
            ),
            (
                b"default_effort:$r(" + old_efforts + b").optional()",
                b"default_effort:$r(" + new_efforts + b").optional()",
            ),
        )

    return (
        (
            b"l.data.data.filter((p)=>/(claude|anthropic)/i.test(p.id))",
            b"l.data.data.filter((p)=>p.id)",
        ),
        (
            b'model:Nr(["sonnet","opus","haiku","fable"]).optional().describe(`Optional model override for this agent.',
            b'model:N().optional().describe(`Optional model override for this agent.',
        ),
        (b"Optional model override for this agent.", b"Model."),
        (
            b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
            b"Agents: .claude/agents/ or ~/.claude/agents/.",
        ),
        (b"function Wmf(){return!1}", b"function Wmf(){return!0}"),
        (
            b"async function Vmf(e){if(!Wmf())return;if(Ta())return;try",
            b"async function Vmf(e){if(!Wmf())return;try",
        ),
        (
            b"async function Epu(e){if(!Spu())return;if(Ta())return;try",
            b"async function Epu(e){if(!Spu())return;try",
        ),
        (
            b"qmf=ve(()=>Se({id:N(),max_input_tokens:at().optional(),max_tokens:at().optional()}).strip())",
            b"qmf=ve(()=>Se({id:N(),max_input_tokens:at().optional(),max_tokens:at().optional(),default_effort:N().optional(),auto_compact_window:at().optional()}).strip())",
        ),
        (
            b"function Qmf(e,t){if(ES(e))return 1e6;if(t?.includes(dz.header)&&mz(e))return 1e6;if(U1(e))return 1e6;let r=tri(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;",
            b"function Qmf(e,t){if(ES(e)&&Eo(e).startsWith(\"claude-\"))return 1e6;let r=Gmf(e)?.max_input_tokens;if(r>0)return r;if(t?.includes(dz.header)&&mz(e))return 1e6;if(U1(e))return 1e6;r=tri(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;",
        ),
        (
            b'function sJe(e){return BT(Eo(e))?.default_effort??"high"}',
            b'function sJe(e){return Gmf(e)?.default_effort??BT(Eo(e))?.default_effort??"high"}',
        ),
        (
            b"function Nq(e,t,r=u0()){let n=Eo(e),o=hC(e,r);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
            b"function Nq(e,t,r=u0()){let n=Eo(e),o=hC(e,r),Za=Gmf(e)?.auto_compact_window;if(Za)o=Math.min(o,Za);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
        ),
        (
            b'let a=i.replacesDefault?void 0:Niy(n);if(a!==void 0)return{window:Math.min(o,a),configured:a,source:"model-default"};if(zx()',
            b'let a=i.replacesDefault?void 0:Niy(n);if(a!==void 0)return{window:Math.min(o,a),configured:a,source:"model-default"};if(Za)return{window:o,configured:o,source:"model-default"};if(zx()',
        ),
        (
            b"let s=Gmf(e);if(s?.max_tokens&&s.max_tokens>=4096)r=s.max_tokens,t=Math.min(t,r)",
            b"let s=Gmf(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
        ),
        (
            b"default_effort:Nr(" + old_efforts + b").optional()",
            b"default_effort:Nr(" + new_efforts + b").optional()",
        ),
    )


PATCHES = {kind: _base_patches(kind) for kind in OFFICIAL_SHA256}


def identify(path: Path) -> str:
    with path.open("rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return executable_kind(data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    kind = identify(args.source)
    if kind not in OFFICIAL_SHA256:
        raise ValueError(f"2.1.226 patcher does not support {kind!r}")
    actual = sha256(args.source)
    if actual != OFFICIAL_SHA256[kind]:
        raise ValueError(f"refusing unknown {kind} binary: sha256={actual}")
    patch_copy(args.source, args.output, PATCHES[kind])
    if kind == "darwin-arm64":
        sign_macos(args.output, Path(__file__).with_name("macos-entitlements.plist"))
    print(f"kind={kind}")
    print(f"source_sha256={actual}")
    print(f"patched_sha256={sha256(args.output)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
