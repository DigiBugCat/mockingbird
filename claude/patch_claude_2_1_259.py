#!/usr/bin/env python3
"""Patch Claude Code 2.1.259's platform-specific embedded Bun module graph."""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256, sign_macos


OFFICIAL_SHA256 = {
    "darwin-arm64": "884baa38fe1a624be25c4a91568bf5a08b5cf4e7d7acf29b7760e3525d964898",
    "linux-x86_64": "f7dd62ae415378018cd21dd950eb3bac174ab085830304d3b8b098146bfd47b6",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind not in OFFICIAL_SHA256:
        raise ValueError(f"2.1.259 patcher does not support {kind!r}")

    if kind == "linux-x86_64":
        return (
            (
                b"F.data.data.filter((ne)=>/(claude|anthropic)/i.test(ne.id))",
                b"F.data.data.filter((ne)=>ne.id)",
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
            b'var LL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional()}).strip())',
            b'var LL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional(),default_effort:i().optional(),auto_compact_window:A().optional(),effort_levels:T(i()).optional()}).strip())',
            ),
            (b"function r5t(){return!1}", b"function r5t(){return!0}"),
            (b"Human-readable display name", b"Display name"),
            (b"Description of the model's capabilities", b"Capabilities"),
            (b"Available effort levels for this model", b"Effort levels"),
            (
                b"Whether this model supports adaptive thinking (Claude decides when and how much to think)",
                b"Adaptive thinking",
            ),
            (b"Whether this model supports fast mode", b"Fast mode"),
            (b"Whether this model supports auto mode", b"Auto mode"),
            (
            b"function KL(e,n){if(nu(e))return 1e6;",
            b"function KL(e,n){if(nu(e))return 1e6;let c=zL(e)?.max_input_tokens;if(c>0)return c;",
            ),
            (
            b"function j8t(...e){return Wa(...e)?.effort_levels?.map((n)=>n.trim().toLowerCase())}",
            b"function j8t(...e){return(Wa(...e)?.effort_levels??zL(e[0])?.effort_levels)?.map((n)=>n.trim().toLowerCase())}",
            ),
            (
            b"function Fsr(...e){let n=Wa(...e)?.default_effort;",
            b"function Fsr(...e){let n=Wa(...e)?.default_effort??zL(e[0])?.default_effort;",
            ),
            (
            b"function zL(e){if(!r5t())return;let n=UL(Xp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r);if(o)return o;return n.find((d)=>r.includes(d.id.toLowerCase()))}",
            b"function zL(e){if(!r5t())return;let n=UL(Xp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((d)=>d.id.toLowerCase()===r)??n.find((d)=>r.includes(d.id.toLowerCase()));if(o)(globalThis.__mbc??={})[r]=o;return o}",
            ),
            (
            b"function wH(e,n,r=np()){let o=Ve(e),d=Wf(e,r),p=Ikn(e,o),y=p?.declared,k=p!==void 0&&p.believed===p.declared;",
            b"function wH(e,n,r=np()){let o=Ve(e),d=Wf(e,r),p=Ikn(e,o),y=p?.declared,k=p!==void 0&&p.believed===p.declared,Za=(globalThis.__mbc??{})[e.toLowerCase()]?.auto_compact_window;if(Za)d=Math.min(d,Za);",
            ),
            (
            b'let F=v.replacesDefault?void 0:Yno(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};',
            b'let F=v.replacesDefault?void 0:Yno(o);if(F!==void 0)return{window:Math.min(d,F),configured:F,source:"model-default"};if(Za)return{window:d,configured:d,source:"model-default"};',
            ),
            (
            b'agentType:"Explore",whenToUse:g7r,whenToUseLean:h7r,disallowedTools:[_t,...hse,sy,qt,Gn,Sc],source:"built-in",baseDir:"built-in",model:"inherit",omitClaudeMd:!0,getSystemPrompt:()=>m7r()',
            b'agentType:"Explore",whenToUse:g7r,whenToUseLean:h7r,disallowedTools:[_t,...hse,sy,qt,Gn,Sc],source:"built-in",baseDir:"built-in",model:"gpt-5.6-luna",effort:"max",omitClaudeMd:!0,getSystemPrompt:()=>m7r()',
            ),
            (b"function Vn(n){return Math.min(16,Math.max(2,n-2))}", b"function Vn(n){return 32}"),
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
            b'var bL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional()}).strip())',
            b'var bL=m(()=>c({id:i(),max_input_tokens:A().optional(),max_tokens:A().optional(),default_effort:i().optional(),auto_compact_window:A().optional(),effort_levels:R(i()).optional()}).strip())',
        ),
        (b"function _Kt(){return!1}", b"function _Kt(){return!0}"),
        (b"Human-readable display name", b"Display name"),
        (b"Description of the model's capabilities", b"Capabilities"),
        (b"Available effort levels for this model", b"Effort levels"),
        (
            b"Whether this model supports adaptive thinking (Claude decides when and how much to think)",
            b"Adaptive thinking",
        ),
        (b"Whether this model supports fast mode", b"Fast mode"),
        (b"Whether this model supports auto mode", b"Auto mode"),
        (
            b"function wL(e,n){if(ou(e))return 1e6;",
            b"function wL(e,n){if(ou(e))return 1e6;let c=yL(e)?.max_input_tokens;if(c>0)return c;",
        ),
        (
            b"function nKt(...e){return Wa(...e)?.effort_levels?.map((n)=>n.trim().toLowerCase())}",
            b"function nKt(...e){return(Wa(...e)?.effort_levels??yL(e[0])?.effort_levels)?.map((n)=>n.trim().toLowerCase())}",
        ),
        (
            b"function far(...e){let n=Wa(...e)?.default_effort;",
            b"function far(...e){let n=Wa(...e)?.default_effort??yL(e[0])?.default_effort;",
        ),
        (
            b"function yL(e){if(!_Kt())return;let n=AL(Kp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((p)=>p.id.toLowerCase()===r);if(o)return o;return n.find((p)=>r.includes(p.id.toLowerCase()))}",
            b"function yL(e){if(!_Kt())return;let n=AL(Kp());if(!n||n.length===0)return;let r=e.toLowerCase(),o=n.find((p)=>p.id.toLowerCase()===r)??n.find((p)=>r.includes(p.id.toLowerCase()));if(o)(globalThis.__mbc??={})[r]=o;return o}",
        ),
        (
            b"function Ew(e,n,r=tf()){let o=ze(e),f=Wp(e,r),p=Vvn(e,o),y=p?.declared,v=p!==void 0&&p.believed===p.declared;",
            b"function Ew(e,n,r=tf()){let o=ze(e),f=Wp(e,r),p=Vvn(e,o),y=p?.declared,v=p!==void 0&&p.believed===p.declared,Za=(globalThis.__mbc??{})[e.toLowerCase()]?.auto_compact_window;if(Za)f=Math.min(f,Za);",
        ),
        (
            b'let F=C.replacesDefault?void 0:Dno(o);if(F!==void 0)return{window:Math.min(f,F),configured:F,source:"model-default"};',
            b'let F=C.replacesDefault?void 0:Dno(o);if(F!==void 0)return{window:Math.min(f,F),configured:F,source:"model-default"};if(Za)return{window:f,configured:f,source:"model-default"};',
        ),
        (
            b'source:"built-in",baseDir:"built-in",model:"inherit",omitClaudeMd:!0,getSystemPrompt:()=>e7r()',
            b'source:"built-in",baseDir:"built-in",model:"gpt-5.6-luna",effort:"max",omitClaudeMd:!0,getSystemPrompt:()=>e7r()',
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
        raise ValueError(f"2.1.259 patcher does not support {kind!r}")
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
