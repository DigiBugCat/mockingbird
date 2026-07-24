#!/usr/bin/env python3
"""Patch Claude Code 2.1.219's embedded Bun module graph."""

from __future__ import annotations

import argparse
import mmap
from pathlib import Path

from bun_executable import executable_kind, patch_copy, sha256, sign_macos


OFFICIAL_SHA256 = {
    "linux-x86_64": "22cfd6f5b3061c0391ba84e9cf8c9deaa37783aac18b004d42ec061e98f00691",
    "darwin-arm64": "a8e806faaefac53c7a0f26523d8a45c60dbef3407b14ef990c75765d08febc82",
}


def _base_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        validator, memo = "v", "Se"
        capabilities, capability = "rZc", "sZc"
        capability_enabled, capability_fetch, headless = "iZc", "aZc", "ca"
        one_million, normalize, beta, beta_capable, other_one_million = "Wb", "lo", "v_e", "Q8", "HP"
        context_limit, context_override, env, default_context = "cZc", "uro", "Z", "yer"
        normalize_model = "vi"
        default_effort, catalog = "ait", "vw"
        compact, beta_headers, context = "o7", "OA", "Xv"
        compact_next = "zVe"
        history_current, history, history_enabled, history_usage = "un", "dn", "lt", "cIe"
        history_aggregate = "KMd"
        assistant, model = "Rn", "Ji"
        structured_result = "yr"
        usage_total = "Rr"
        gateway_discovery, gateway_enabled = "KIc", "qIc"
    elif kind == "darwin-arm64":
        validator, memo = "E", "Se"
        capabilities, capability = "lZc", "pZc"
        capability_enabled, capability_fetch, headless = "dZc", "fZc", "ca"
        one_million, normalize, beta, beta_capable, other_one_million = "Wb", "lo", "Cye", "tG", "DH"
        context_limit, context_override, env, default_context = "hZc", "pro", "Z", "her"
        normalize_model = "Ei"
        default_effort, catalog = "lit", "Ew"
        compact, beta_headers, context = "aY", "Mv", "JE"
        compact_next = "JGe"
        history_current, history, history_enabled, history_usage = "un", "dn", "lt", "dIe"
        history_aggregate = "rMd"
        assistant, model = "Dn", "Xi"
        structured_result = "_r"
        usage_total = "Dr"
        gateway_discovery, gateway_enabled = "QIc", "YIc"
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
        f"function {context_limit}(e,t){{if({one_million}(e))return 1e6;"
        f"if(t?.includes({beta}.header)&&{beta_capable}(e))return 1e6;if({other_one_million}(e))return 1e6;"
        f"let r={context_override}(e);if(r!==null)return r;let n={env}.CLAUDE_CODE_MAX_CONTEXT_TOKENS;"
        f"if(n!==void 0&&n>0&&!{normalize}({normalize_model}(e)).startsWith(\"claude-\"))return n;return {default_context}}}"
    ).encode()
    context_after = (
        f"function {context_limit}(e,t){{if({one_million}(e)&&{normalize}(e).startsWith(\"claude-\"))return 1e6;"
        f"let r={capability}(e)?.max_input_tokens;if(r>0)return r;if(t?.includes({beta}.header)&&{beta_capable}(e))return 1e6;"
        f"if({other_one_million}(e))return 1e6;r={context_override}(e);if(r!==null)return r;"
        f"let n={env}.CLAUDE_CODE_MAX_CONTEXT_TOKENS;if(n!==void 0&&n>0&&!{normalize}({normalize_model}(e)).startsWith(\"claude-\"))return n;"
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
    output_after = f"let s={capability}(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)".encode()
    history_before = (
        f"{history_current},{history}={history_enabled}?[]:void 0,{structured_result},{usage_total}=0"
    ).encode()
    history_after = f"{history_current},{history}=[],{structured_result},{usage_total}=0".encode()
    usage_before = (
        f"if({history_current}={assistant},{history}?.push({assistant}),!{assistant}.isApiErrorMessage){{"
        f"{usage_total}={history_usage}({assistant}.message.usage);let {model}={assistant}.message.model;"
    ).encode()
    usage_after = (
        f"if({history_current}={assistant},{history}.push({assistant}),!{assistant}.isApiErrorMessage){{"
        f"{usage_total}={history_aggregate}({history}.toReversed(),new Set);let {model}={assistant}.message.model;"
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
            f"function {capability_enabled}(){{return!1}}".encode(),
            f"function {capability_enabled}(){{return!0}}".encode(),
        ),
        (
            f"async function {capability_fetch}(){{if(!{capability_enabled}())return;if({headless}())return;try".encode(),
            f"async function {capability_fetch}(){{if(!{capability_enabled}())return;try".encode(),
        ),
        (
            f"async function {gateway_discovery}(){{if(!{gateway_enabled}())return;if({headless}())return;try".encode(),
            f"async function {gateway_discovery}(){{if(!{gateway_enabled}())return;try".encode(),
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
