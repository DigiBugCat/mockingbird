#!/usr/bin/env python3
"""Patch Claude Code 2.1.258's platform-specific embedded Bun module graph."""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256, sign_macos


OFFICIAL_SHA256 = {
    "darwin-arm64": "b63136194160791c27cfa7b0403060d85eb0752991625fde8c09f9acacb17c78",
    "linux-x86_64": "704f1334ac65d3e89e1c6c1d7663293ad786a6166afdb71b5075337df630f976",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind not in OFFICIAL_SHA256:
        raise ValueError(f"2.1.258 patcher does not support {kind!r}")

    if kind == "linux-x86_64":
        return (
            (
                b"B.data.data.filter((ne)=>/(claude|anthropic)/i.test(ne.id))",
                b"B.data.data.filter((ne)=>ne.id)",
            ),
            (
                b"l.data.data.filter((c)=>/(claude|anthropic)/i.test(c.id))",
                b"l.data.data.filter((c)=>c.id)",
            ),
            (
                b'model:ee(["sonnet","opus","haiku","fable"]).optional().describe(`Optional model override for this agent.',
                b'model:i().optional().describe(`Optional model override for this agent.',
            ),
            (b"Optional model override for this agent.", b"Model."),
            (
                b"Read-only search agent for broad fan-out searches \\u2014 when answering means sweeping many files, directories, or naming conventions and you only need the conclusion, not the file dumps.",
                b"Read-only code search.",
            ),
            (
                b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
                b"Agents: .claude/agents/ or ~/.claude/agents/.",
            ),
            (
                b'var yL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional()}).strip())',
                b'var yL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional(),default_effort:i().optional(),auto_compact_window:A().optional(),effort_levels:T(i()).optional()}).strip())',
            ),
            (b"function K4t(){return!1}", b"function K4t(){return!0}"),
            (b"Human-readable display name", b"Display name"),
            (b"Description of the model's capabilities", b"Capabilities"),
            (b"Available effort levels for this model", b"Effort levels"),
            (
                b"function ML(e,n){if(Xc(e))return 1e6;",
                b"function ML(e,n){if(Xc(e))return 1e6;let c=RL(e)?.max_input_tokens;if(c>0)return c;",
            ),
            (
                b"function L4t(...e){return La(...e)?.effort_levels?.map((n)=>n.trim().toLowerCase())}",
                b"function L4t(...e){return(La(...e)?.effort_levels??RL(e[0])?.effort_levels)?.map((n)=>n.trim().toLowerCase())}",
            ),
            (
                b"function yrr(...e){let n=La(...e)?.default_effort;",
                b"function yrr(...e){let n=La(...e)?.default_effort??RL(e[0])?.default_effort;",
            ),
            (
                b"function RL(e){if(!K4t())return;let n=vL(zp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r);if(o)return o;return n.find((d)=>r.includes(d.id.toLowerCase()))}",
                b"function RL(e){if(!K4t())return;let n=vL(zp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r)??n.find((d)=>r.includes(d.id.toLowerCase()));if(o)(globalThis.__mbc??={})[r]=o;return o}",
            ),
            (
                b"function wv(e,n,r=Jf()){let o=Ve(e),d=Nf(e,r),p=NEn(e,o),y=p?.declared,k=p!==void 0&&p.believed===p.declared;",
                b"function wv(e,n,r=Jf()){let o=Ve(e),d=Nf(e,r),p=NEn(e,o),y=p?.declared,k=p!==void 0&&p.believed===p.declared,Za=(globalThis.__mbc??{})[e.toLowerCase()]?.auto_compact_window;if(Za)d=Math.min(d,Za);",
            ),
            (
                b'let F=v.replacesDefault?void 0:x9r(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};',
                b'let F=v.replacesDefault?void 0:x9r(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};if(Za)return{window:d,configured:d,source:"model-default"};',
            ),
            (
                b'agentType:"Explore",whenToUse:h6r,whenToUseLean:y6r,disallowedTools:[_t,...Eie,ty,Vt,jn,pc],source:"built-in",baseDir:"built-in",model:"inherit",omitClaudeMd:!0,getSystemPrompt:()=>g6r()',
                b'agentType:"Explore",whenToUse:h6r,whenToUseLean:y6r,disallowedTools:[_t,...Eie,ty,Vt,jn,pc],source:"built-in",baseDir:"built-in",model:"gpt-5.6-luna",effort:"max",omitClaudeMd:!0,getSystemPrompt:()=>g6r()',
            ),
            (b"function Hn(n){return Math.min(16,Math.max(2,n-2))}", b"function Hn(n){return 32}"),
        )

    return (
        (
            b"B.data.data.filter((ne)=>/(claude|anthropic)/i.test(ne.id))",
            b"B.data.data.filter((ne)=>ne.id)",
        ),
        (
            b"l.data.data.filter((c)=>/(claude|anthropic)/i.test(c.id))",
            b"l.data.data.filter((c)=>c.id)",
        ),
        (
            b'model:ee(["sonnet","opus","haiku","fable"]).optional().describe(`Optional model override for this agent.',
            b'model:i().optional().describe(`Optional model override for this agent.',
        ),
        (b"Optional model override for this agent.", b"Model."),
        (
            b"Read-only search agent for broad fan-out searches \\u2014 when answering means sweeping many files, directories, or naming conventions and you only need the conclusion, not the file dumps.",
            b"Read-only code search.",
        ),
        (
            b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
            b"Agents: .claude/agents/ or ~/.claude/agents/.",
        ),
        (
            b'var gL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional()}).strip())',
            b'var gL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional(),default_effort:i().optional(),auto_compact_window:A().optional(),effort_levels:R(i()).optional()}).strip())',
        ),
        (b"function lzt(){return!1}", b"function lzt(){return!0}"),
        (b"Human-readable display name", b"Display name"),
        (b"Description of the model's capabilities", b"Capabilities"),
        (b"Available effort levels for this model", b"Effort levels"),
        (
            b"function bL(e,n){if(Qc(e))return 1e6;",
            b"function bL(e,n){if(Qc(e))return 1e6;let c=mL(e)?.max_input_tokens;if(c>0)return c;",
        ),
        (
            b"function z4t(...e){return Ua(...e)?.effort_levels?.map((n)=>n.trim().toLowerCase())}",
            b"function z4t(...e){return(Ua(...e)?.effort_levels??mL(e[0])?.effort_levels)?.map((n)=>n.trim().toLowerCase())}",
        ),
        (
            b"function Grr(...e){let n=Ua(...e)?.default_effort;",
            b"function Grr(...e){let n=Ua(...e)?.default_effort??mL(e[0])?.default_effort;",
        ),
        (
            b"function mL(e){if(!lzt())return;let n=_L(Ip());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r);if(o)return o;return n.find((d)=>r.includes(d.id.toLowerCase()))}",
            b"function mL(e){if(!lzt())return;let n=_L(Ip());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r)??n.find((d)=>r.includes(d.id.toLowerCase()));if(o)(globalThis.__mbc??={})[r]=o;return o}",
        ),
        (
            b"function vC(e,n,r=Yp()){let o=ze(e),d=Np(e,r),f=tAn(e,o),_=f?.declared,v=f!==void 0&&f.believed===f.declared;",
            b"function vC(e,n,r=Yp()){let o=ze(e),d=Np(e,r),f=tAn(e,o),_=f?.declared,v=f!==void 0&&f.believed===f.declared,Za=(globalThis.__mbc??{})[e.toLowerCase()]?.auto_compact_window;if(Za)d=Math.min(d,Za);",
        ),
        (
            b'let F=C.replacesDefault?void 0:f9r(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};',
            b'let F=C.replacesDefault?void 0:f9r(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};if(Za)return{window:d,configured:d,source:"model-default"};',
        ),
        (
            b'source:"built-in",baseDir:"built-in",model:"inherit",omitClaudeMd:!0,getSystemPrompt:()=>t5r()',
            b'source:"built-in",baseDir:"built-in",model:"gpt-5.6-luna",effort:"max",omitClaudeMd:!0,getSystemPrompt:()=>t5r()',
        ),
        (b"function Vn(n){return Math.min(16,Math.max(2,n-2))}", b"function Vn(n){return 32}"),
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
        raise ValueError(f"2.1.258 patcher does not support {kind!r}")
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
