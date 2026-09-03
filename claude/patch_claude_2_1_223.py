#!/usr/bin/env python3
"""Patch Claude Code 2.1.223's embedded Bun module graph (linux-x86_64).

2.1.223 is not a clean rename bump from 2.1.220: several regions the patches
target were restructured (the compact/context helpers, the auth chain, the SDK
builder). This file re-derives the transport + capability-metadata patches
against the 223 linux build. It is linux-only for now.

Two 2.1.220 patches are deliberately NOT ported here:
  * The workflow usage-aggregate fix rerouted to an upstream helper that used
    `.toReversed()`; that helper was removed in 223 (`toReversed` occurs zero
    times), so there is nothing to reroute to. 223's native token accounting
    stands.
  * The `none` effort level (slider/schema/thinking integration) is deferred:
    223 moved the resolved-effort variable off `U`, and getting it wrong
    silently corrupts native-Claude thinking. Tracked separately.
"""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256


OFFICIAL_SHA256 = {
    "linux-x86_64": "98226474f802e3094d6a86c5ade8883c16206d0fcb5c400b7401c800063e99d7",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind != "linux-x86_64":
        raise ValueError(f"2.1.223 patcher is linux-x86_64 only for now, got kind={kind!r}")

    schema_before = (
        b"xKp=ve(()=>w.object({id:w.string(),max_input_tokens:w.number().optional(),"
        b"max_tokens:w.number().optional()}).strip())"
    )
    schema_after = (
        b"xKp=ve(()=>w.object({id:w.string(),max_input_tokens:w.number().optional(),"
        b"max_tokens:w.number().optional(),default_effort:w.string().optional(),"
        b"auto_compact_window:w.number().optional()}).strip())"
    )
    context_before = (
        b"function $Kp(e,t){if(Bb(e))return 1e6;"
        b"if(t?.includes(J5.header)&&Z5(e))return 1e6;if(IO(e))return 1e6;"
        b"let r=q9o(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;"
        b'if(n!==void 0&&n>0&&!to(Bi(e)).startsWith("claude-"))return n;return Mfr}'
    )
    context_after = (
        b'function $Kp(e,t){if(Bb(e)&&to(e).startsWith("claude-"))return 1e6;'
        b"let r=RKp(e)?.max_input_tokens;if(r>0)return r;"
        b"if(t?.includes(J5.header)&&Z5(e))return 1e6;if(IO(e))return 1e6;"
        b"r=q9o(e);if(r!==null)return r;let n=te.CLAUDE_CODE_MAX_CONTEXT_TOKENS;"
        b'if(n!==void 0&&n>0&&!to(Bi(e)).startsWith("claude-"))return n;return Mfr}'
    )
    # 223 gives the compact helper a `r=mT()` default param and takes context as
    # (e,r); the auto_compact_window clamp still slots in before the env check.
    compact_before = (
        b"function S3(e,t,r=mT()){let n=to(e),o=wA(e,r);"
        b"if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
    )
    compact_after = (
        b"function S3(e,t,r=mT()){let n=to(e),o=wA(e,r),"
        b"u=RKp(e)?.auto_compact_window;if(u)o=Math.min(o,u);"
        b"if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
    )
    output_before = (
        b"let s=RKp(e);if(s?.max_tokens&&s.max_tokens>=4096)r=s.max_tokens,t=Math.min(t,r)"
    )
    output_after = b"let s=RKp(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)"

    return (
        (
            b'a.data.data.filter((d)=>/(claude|anthropic)/i.test(d.id))',
            b"a.data.data.filter((d)=>d.id)",
        ),
        (
            b'w.enum(["sonnet","opus","haiku","fable"])',
            b"w.string()",
        ),
        (b"Optional model override for this agent.", b"Model."),
        (
            b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
            b"Agents: .claude/agents/ or ~/.claude/agents/.",
        ),
        (b"function HKp(){return!1}", b"function HKp(){return!0}"),
        (
            b"async function LKp(){if(!HKp())return;if(ga())return;try",
            b"async function LKp(){if(!HKp())return;try",
        ),
        (
            b"async function pJc(){if(!cJc())return;if(ga())return;try",
            b"async function pJc(){if(!cJc())return;try",
        ),
        (schema_before, schema_after),
        (context_before, context_after),
        (
            b'function ldt(e){return DE(to(e))?.default_effort??"high"}',
            b'function ldt(e){return RKp(e)?.default_effort??DE(to(e))?.default_effort??"high"}',
        ),
        (compact_before, compact_after),
        (
            b'return{window:o,configured:o,source:"auto"}}function i7e(e,t)',
            b'return{window:o,configured:o,source:u?"model-default":"auto"}}function i7e(e,t)',
        ),
        (output_before, output_after),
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
        raise ValueError(f"2.1.223 patcher supports linux-x86_64 only, got {kind!r}")
    actual = sha256(args.source)
    expected = OFFICIAL_SHA256[kind]
    if actual != expected:
        raise ValueError(f"refusing unknown {kind} binary: sha256={actual}")
    patch_copy(args.source, args.output, PATCHES[kind])
    print(f"kind={kind}")
    print(f"source_sha256={actual}")
    print(f"patched_sha256={sha256(args.output)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
