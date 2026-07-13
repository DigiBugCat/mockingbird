#!/usr/bin/env python3
"""Patch Claude Code 2.1.207's embedded Bun module graph on a copied ELF."""

from __future__ import annotations

import argparse
import hashlib
import mmap
import os
import shutil
import struct
from pathlib import Path


EXPECTED_SHA256 = "85e7e988a392d859f90802ca21fb26e89d3c9ab527f5ed0b08df3955e34d5c83"
TRAILER = b"\n---- Bun! ----\n"
OFFSETS = struct.Struct("<QIIIIII")
MODULE_SIZE = 52

PATCHES = (
    (
        b'a.data.data.filter((d)=>/^(claude|anthropic)/i.test(d.id))',
        b"a.data.data.filter((d)=>d.id)",
    ),
    (
        b'E.enum(["sonnet","opus","haiku","fable"])',
        b"E.string()",
    ),
    (
        b"Optional model override for this agent.",
        b"Model.",
    ),
    (
        b'The /agents wizard has been removed.\n\nAsk Claude to create or update subagents for you (e.g. "create a code-reviewer subagent that ..."),\nor edit the files directly:\n  \\u2022 .claude/agents/       (this project)\n  \\u2022 ~/.claude/agents/     (all projects)\n\nDocs: ${"https://code.claude.com/docs/en/sub-agents"}',
        b'Agents: .claude/agents/ or ~/.claude/agents/.',
    ),
    (
        b"function eyc(){return!1}",
        b"function eyc(){return!0}",
    ),
    (
        b"async function ryc(){if(!eyc())return;if(ha())return;try",
        b"async function ryc(){if(!eyc())return;try",
    ),
    (
        b"async function NGl(){if(!MGl())return;if(ha())return;try",
        b"async function NGl(){if(!MGl())return;try",
    ),
    (
        b"Jgc=Se(()=>E.object({id:E.string(),max_input_tokens:E.number().optional(),max_tokens:E.number().optional()}).strip())",
        b"Jgc=Se(()=>E.object({id:E.string(),max_input_tokens:E.number().optional(),max_tokens:E.number().optional(),default_effort:E.string().optional(),auto_compact_window:E.number().optional()}).strip())",
    ),
    (
        b'function oyc(e,t){if(LS(e))return 1e6;if(t?.includes(xpe.header)&&jG(e))return 1e6;if(TP(e))return 1e6;let r=vFn(e);if(r!==null)return r;let n=be.CLAUDE_CODE_MAX_CONTEXT_TOKENS;if(n!==void 0&&n>0&&!ao(Zo(e)).startsWith("claude-"))return n;return ADr}',
        b'function oyc(e,t){if(LS(e)&&ao(e).startsWith("claude-"))return 1e6;let r=tyc(e)?.max_input_tokens;if(r>0)return r;if(t?.includes(xpe.header)&&jG(e))return 1e6;if(TP(e))return 1e6;r=vFn(e);if(r!==null)return r;let n=be.CLAUDE_CODE_MAX_CONTEXT_TOKENS;if(n!==void 0&&n>0&&!ao(Zo(e)).startsWith("claude-"))return n;return ADr}',
    ),
    (
        b'function TXe(e){return j0(ao(e))?.default_effort??"high"}',
        b'function TXe(e){return tyc(e)?.default_effort??j0(ao(e))?.default_effort??"high"}',
    ),
    (
        b"function q9(e,t){let r=ao(e),n=UE(),o=sT(e,n);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
        b"function q9(e,t){let r=ao(e),n=UE(),o=sT(e,n),u=tyc(e)?.auto_compact_window;if(u)o=Math.min(o,u);if(process.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)",
    ),
    (
        b'return{window:o,configured:o,source:"auto"}}function k6e(e,t)',
        b'return{window:o,configured:o,source:u?"model-default":"auto"}}function k6e(e,t)',
    ),
    (
        b"let s=tyc(e);if(s?.max_tokens&&s.max_tokens>=4096)r=s.max_tokens,t=Math.min(t,r)",
        b"let s=tyc(e)?.max_tokens;if(s>=4096)r=s,t=Math.min(t,r)",
    ),
    (
        b"It,fr=_t?[]:void 0,jr,hn=0",
        b"It,fr=[],jr,hn=0",
    ),
    (
        b"if(It=rs,fr?.push(rs),!rs.isApiErrorMessage){hn=Dwe(rs.message.usage);let Ks=rs.message.model;",
        b"if(It=rs,fr?.push(rs),!rs.isApiErrorMessage){hn=QHu(fr.toReversed(),new Set);let Ks=rs.message.model;",
    ),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def c_string(data: mmap.mmap, start: int) -> bytes:
    end = data.find(b"\0", start)
    if end < 0:
        raise ValueError("unterminated ELF section name")
    return data[start:end]


def find_elf_section(data: mmap.mmap, target: bytes) -> tuple[int, int]:
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected a little-endian ELF64 executable")
    section_table = struct.unpack_from("<Q", data, 0x28)[0]
    section_size = struct.unpack_from("<H", data, 0x3A)[0]
    section_count = struct.unpack_from("<H", data, 0x3C)[0]
    names_index = struct.unpack_from("<H", data, 0x3E)[0]
    if section_size != 64 or names_index >= section_count:
        raise ValueError("unsupported ELF section table")

    names_header = section_table + names_index * section_size
    names_offset, names_length = struct.unpack_from("<QQ", data, names_header + 24)
    names_end = names_offset + names_length
    for index in range(section_count):
        header = section_table + index * section_size
        name_offset = struct.unpack_from("<I", data, header)[0]
        if name_offset >= names_length:
            continue
        name = c_string(data, names_offset + name_offset)
        if name == target:
            offset, length = struct.unpack_from("<QQ", data, header + 24)
            return offset, length
    raise ValueError(f"ELF section {target!r} not found before {names_end}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    actual = sha256(args.source)
    if actual != EXPECTED_SHA256:
        raise ValueError(f"refusing unknown binary: sha256={actual}")
    shutil.copy2(args.source, args.output)
    os.chmod(args.output, args.output.stat().st_mode | 0o111)

    with args.output.open("r+b") as handle, mmap.mmap(handle.fileno(), 0) as data:
        section_offset, section_length = find_elf_section(data, b".bun")
        payload_length = struct.unpack_from("<Q", data, section_offset)[0]
        payload_base = section_offset + 8
        if payload_length > section_length - 8:
            raise ValueError("Bun payload exceeds its ELF section")
        payload_end = payload_base + payload_length
        if data[payload_end - len(TRAILER) : payload_end] != TRAILER:
            raise ValueError("Bun trailer missing")

        offsets_at = payload_end - len(TRAILER) - OFFSETS.size
        (
            byte_count,
            modules_offset,
            modules_length,
            entry_point_id,
            _argv_offset,
            _argv_length,
            _flags,
        ) = OFFSETS.unpack_from(data, offsets_at)
        if byte_count != offsets_at - payload_base:
            raise ValueError("Bun offsets do not line up with the payload")
        if modules_length % MODULE_SIZE or entry_point_id >= modules_length // MODULE_SIZE:
            raise ValueError("invalid Bun module table")

        record = payload_base + modules_offset + entry_point_id * MODULE_SIZE
        name_offset, name_length = struct.unpack_from("<II", data, record)
        contents_offset, contents_length = struct.unpack_from("<II", data, record + 8)
        name = data[payload_base + name_offset : payload_base + name_offset + name_length]
        if not name.endswith(b"/src/entrypoints/cli.js"):
            raise ValueError(f"unexpected entry point {name!r}")

        source_start = payload_base + contents_offset
        source_end = source_start + contents_length
        source = bytes(data[source_start:source_end])
        for before, replacement in PATCHES:
            count = source.count(before)
            if count != 1:
                raise ValueError(f"expected one occurrence of {before!r}, found {count}")
            source = source.replace(before, replacement, 1)
        if len(source) > contents_length:
            raise ValueError(f"patched source exceeds its Bun span by {len(source) - contents_length} bytes")
        source += b" " * (contents_length - len(source))
        data[source_start:source_end] = source

        # The executable normally runs JSC bytecode instead of the embedded source.
        # Clearing the entry module's bytecode span makes Bun parse our patched source.
        struct.pack_into("<II", data, record + 24, 0, 0)
        data.flush()

    print(f"source_sha256={actual}")
    print(f"patched_sha256={sha256(args.output)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
