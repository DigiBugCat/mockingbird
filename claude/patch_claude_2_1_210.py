#!/usr/bin/env python3
"""Patch Claude Code 2.1.210's embedded Bun module graph."""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256, sign_macos


OFFICIAL_SHA256 = {
    "linux-x86_64": "e7d2ceb53ed4c2ced1fe7fc1c6331c98dc5f7b4c9b2722d9c5fa3dd5dff6f719",
    "darwin-arm64": "1b471d62d1117482689d75447f5e050c640da717a5a3c91e6c13792450f8c662",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        validator, memo, provider = "A", "Ee", "Cn"
        capabilities, capability = "C0c", "I0c"
        one_million, normalize, beta, beta_capable, other_one_million = "B_", "uo", "Rfe", "RW", "ZP"
        context_override, env, default_context = "Gjn", "Se", "_8t"
        default_effort, catalog = "ZJe", "mC"
        compact, beta_headers, context = "L9", "fv", "HE"
        compact_next = "DGe"
        output = "tZe"
        history_current, history, history_enabled, history_usage = "Ht", "Rr", "wt", "TTe"
        history_aggregate = "ybu"
    elif kind == "darwin-arm64":
        validator, memo, provider = "v", "Se", "An"
        capabilities, capability = "DAc", "MAc"
        one_million, normalize, beta, beta_capable, other_one_million = "B_", "uo", "Ofe", "Oq", "eL"
        context_override, env, default_context = "G3n", "Te", "gWt"
        default_effort, catalog = "eQe", "m0"
        compact, beta_headers, context = "LV", "fE", "RS"
        compact_next = "M5e"
        output = "rZe"
        history_current, history, history_enabled, history_usage = "Rt", "Hr", "Ct", "xwe"
        history_aggregate = "wbu"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    enum = f'{validator}.enum(["sonnet","opus","haiku","fable"])'.encode()
    string = f"{validator}.string()".encode()
    schema = (
        f"{capabilities}={memo}(()=>{validator}.object({{id:{validator}.string(),max_input_tokens:{validator}.number().optional(),"
        f"max_tokens:{validator}.number().optional()}}).strip())"
    ).encode()
    expanded_schema = (
        f"{capabilities}={memo}(()=>{validator}.object({{id:{validator}.string(),max_input_tokens:{validator}.number().optional(),"
        f"max_tokens:{validator}.number().optional(),default_effort:{validator}.string().optional(),"
        f"auto_compact_window:{validator}.number().optional()}}).strip())"
    ).encode()
    context_before = (
        f"function {'D0c' if kind == 'linux-x86_64' else '$Ac'}(e,t){{if({one_million}(e))return 1e6;"
        f"if(t?.includes({beta}.header)&&{beta_capable}(e))return 1e6;if({other_one_million}(e))return 1e6;"
        f"let r={context_override}(e);if(r!==null)return r;let n={env}.CLAUDE_CODE_MAX_CONTEXT_TOKENS;"
        f"if(n!==void 0&&n>0&&!{normalize}(ri(e)).startsWith(\"claude-\"))return n;return {default_context}}}"
    ).encode()
    context_after = (
        f"function {'D0c' if kind == 'linux-x86_64' else '$Ac'}(e,t){{if({one_million}(e)&&{normalize}(e).startsWith(\"claude-\"))return 1e6;"
        f"let r={capability}(e)?.max_input_tokens;if(r>0)return r;if(t?.includes({beta}.header)&&{beta_capable}(e))return 1e6;"
        f"if({other_one_million}(e))return 1e6;r={context_override}(e);if(r!==null)return r;"
        f"let n={env}.CLAUDE_CODE_MAX_CONTEXT_TOKENS;if(n!==void 0&&n>0&&!{normalize}(ri(e)).startsWith(\"claude-\"))return n;"
        f"return {default_context}}}"
    ).encode()
    compact_before = (
        f"function {compact}(e,t){{let r={normalize}(e),n={beta_headers}(),o={context}(e,n);"
        "if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
    ).encode()
    compact_after = (
        f"function {compact}(e,t){{let r={normalize}(e),n={beta_headers}(),o={context}(e,n),"
        f"u={capability}(e)?.auto_compact_window;if(u)o=Math.min(o,u);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
    ).encode()
    output_before = (
        f"let s={capability}(e);if(s?.max_tokens&&s.max_tokens>=4096)r=s.max_tokens,t=Math.min(t,r)"
    ).encode()
    output_after = (
        f"let s={capability}(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)"
    ).encode()
    history_before = f"{history_current},{history}={history_enabled}?[]:void 0,Wt,pr=0".encode()
    history_after = f"{history_current},{history}=[],Wt,pr=0".encode()
    usage_before = (
        f"if({history_current}=es,{history}?.push(es),!es.isApiErrorMessage){{pr={history_usage}(es.message.usage);let ks=es.message.model;"
    ).encode()
    usage_after = (
        f"if({history_current}=es,{history}?.push(es),!es.isApiErrorMessage){{pr={history_aggregate}({history}.toReversed(),new Set);let ks=es.message.model;"
    ).encode()

    return (
        (b'a.data.data.filter((d)=>/^(claude|anthropic)/i.test(d.id))', b"a.data.data.filter((d)=>d.id)"),
        (enum, string),
        (b"Optional model override for this agent.", b"Model."),
        (
            b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
            b"Agents: .claude/agents/ or ~/.claude/agents/.",
        ),
        (
            f"function {'k0c' if kind == 'linux-x86_64' else 'LAc'}(){{return!1}}".encode(),
            f"function {'k0c' if kind == 'linux-x86_64' else 'LAc'}(){{return!0}}".encode(),
        ),
        (
            f"async function {'R0c' if kind == 'linux-x86_64' else 'NAc'}(){{if(!{'k0c' if kind == 'linux-x86_64' else 'LAc'}())return;if(aa())return;try".encode(),
            f"async function {'R0c' if kind == 'linux-x86_64' else 'NAc'}(){{if(!{'k0c' if kind == 'linux-x86_64' else 'LAc'}())return;try".encode(),
        ),
        (
            f"async function {'fYl' if kind == 'linux-x86_64' else 'yYl'}(){{if(!{'uYl' if kind == 'linux-x86_64' else 'mYl'}())return;if(aa())return;try".encode(),
            f"async function {'fYl' if kind == 'linux-x86_64' else 'yYl'}(){{if(!{'uYl' if kind == 'linux-x86_64' else 'mYl'}())return;try".encode(),
        ),
        (schema, expanded_schema),
        (context_before, context_after),
        (
            f"function {default_effort}(e){{return {catalog}({normalize}(e))?.default_effort??\"high\"}}".encode(),
            f"function {default_effort}(e){{return {capability}(e)?.default_effort??{catalog}({normalize}(e))?.default_effort??\"high\"}}".encode(),
        ),
        (compact_before, compact_after),
        (
            f'return{{window:o,configured:o,source:"auto"}}}}function {compact_next}(e,t)'.encode(),
            f'return{{window:o,configured:o,source:u?"model-default":"auto"}}}}function {compact_next}(e,t)'.encode(),
        ),
        (output_before, output_after),
        (history_before, history_after),
        (usage_before, usage_after),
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
    actual = sha256(args.source)
    expected = OFFICIAL_SHA256[kind]
    if actual != expected:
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
