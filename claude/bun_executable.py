#!/usr/bin/env python3
"""Read and mutate the embedded Bun entry module in supported executables."""

from __future__ import annotations

import hashlib
import mmap
import os
import shutil
import struct
import subprocess
from pathlib import Path


TRAILER = b"\n---- Bun! ----\n"
RCODESIGN_VERSION = "0.29.0"
OFFSETS = struct.Struct("<QIIIIII")
MODULE_SIZE = 52
LC_SEGMENT_64 = 0x19
MACH_HEADER_64 = struct.Struct("<IiiIIIII")
SEGMENT_COMMAND_64 = struct.Struct("<II16sQQQQiiII")
SECTION_64 = struct.Struct("<16s16sQQIIIIIIII")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def executable_kind(data: mmap.mmap) -> str:
    if data[:6] == b"\x7fELF\x02\x01":
        machine = struct.unpack_from("<H", data, 18)[0]
        if machine == 62:
            return "linux-x86_64"
        raise ValueError(f"unsupported ELF machine={machine}")
    if data[:4] == b"\xcf\xfa\xed\xfe":
        _, cpu_type, _, _, _, _, _, _ = MACH_HEADER_64.unpack_from(data, 0)
        if cpu_type == 0x0100000C:
            return "darwin-arm64"
        raise ValueError(f"unsupported Mach-O cpu type={cpu_type:#x}")
    raise ValueError("expected an ELF64 or thin little-endian Mach-O 64 executable")


def _c_string(data: mmap.mmap, start: int) -> bytes:
    end = data.find(b"\0", start)
    if end < 0:
        raise ValueError("unterminated ELF section name")
    return data[start:end]


def _find_elf_bun(data: mmap.mmap) -> tuple[int, int]:
    section_table = struct.unpack_from("<Q", data, 0x28)[0]
    section_size = struct.unpack_from("<H", data, 0x3A)[0]
    section_count = struct.unpack_from("<H", data, 0x3C)[0]
    names_index = struct.unpack_from("<H", data, 0x3E)[0]
    if section_size != 64 or names_index >= section_count:
        raise ValueError("unsupported ELF section table")
    names_header = section_table + names_index * section_size
    names_offset, names_length = struct.unpack_from("<QQ", data, names_header + 24)
    for index in range(section_count):
        header = section_table + index * section_size
        name_offset = struct.unpack_from("<I", data, header)[0]
        if name_offset >= names_length:
            continue
        if _c_string(data, names_offset + name_offset) == b".bun":
            return struct.unpack_from("<QQ", data, header + 24)
    raise ValueError("ELF section b'.bun' not found")


def _find_macho_bun(data: mmap.mmap) -> tuple[int, int]:
    _, _, _, _, command_count, command_bytes, _, _ = MACH_HEADER_64.unpack_from(data, 0)
    command = MACH_HEADER_64.size
    commands_end = command + command_bytes
    for _ in range(command_count):
        if command + 8 > commands_end:
            raise ValueError("Mach-O load commands exceed their declared span")
        command_type, command_size = struct.unpack_from("<II", data, command)
        if command_size < 8 or command + command_size > commands_end:
            raise ValueError("invalid Mach-O load command")
        if command_type == LC_SEGMENT_64:
            values = SEGMENT_COMMAND_64.unpack_from(data, command)
            segment_name, section_count = values[2].rstrip(b"\0"), values[9]
            section = command + SEGMENT_COMMAND_64.size
            if section + section_count * SECTION_64.size > command + command_size:
                raise ValueError("Mach-O sections exceed their load command")
            for index in range(section_count):
                item = SECTION_64.unpack_from(data, section + index * SECTION_64.size)
                section_name, owner = item[0].rstrip(b"\0"), item[1].rstrip(b"\0")
                if segment_name == owner == b"__BUN" and section_name == b"__bun":
                    return item[4], item[3]
        command += command_size
    raise ValueError("Mach-O section __BUN,__bun not found")


def find_bun_section(data: mmap.mmap, kind: str | None = None) -> tuple[int, int]:
    selected = kind or executable_kind(data)
    if selected == "linux-x86_64":
        return _find_elf_bun(data)
    if selected == "darwin-arm64":
        return _find_macho_bun(data)
    raise ValueError(f"unsupported executable kind={selected!r}")


def entry_module(data: mmap.mmap, kind: str | None = None) -> tuple[int, int, int]:
    modules, entry_id = module_records(data, kind)
    name, source, source_length, record = modules[entry_id]
    if not (
        name.endswith(b"/src/entrypoints/cli.js")
        or name == b"/$bunfs/root/cli"
    ):
        raise ValueError(f"unexpected entry point {name!r}")
    return source, source_length, record


def module_records(
    data: mmap.mmap, kind: str | None = None
) -> tuple[list[tuple[bytes, int, int, int]], int]:
    """Return every embedded Bun module and the entry-module index."""
    section, section_length = find_bun_section(data, kind)
    payload_length = struct.unpack_from("<Q", data, section)[0]
    payload = section + 8
    if payload_length > section_length - 8:
        raise ValueError("Bun payload exceeds its executable section")
    payload_end = payload + payload_length
    if data[payload_end - len(TRAILER) : payload_end] != TRAILER:
        raise ValueError("Bun trailer missing")
    offsets_at = payload_end - len(TRAILER) - OFFSETS.size
    byte_count, modules, modules_length, entry_id, _, _, _ = OFFSETS.unpack_from(data, offsets_at)
    if byte_count != offsets_at - payload:
        raise ValueError("Bun offsets do not line up with the payload")
    if modules_length % MODULE_SIZE or entry_id >= modules_length // MODULE_SIZE:
        raise ValueError("invalid Bun module table")
    records = []
    for index in range(modules_length // MODULE_SIZE):
        record = payload + modules + index * MODULE_SIZE
        name_offset, name_length = struct.unpack_from("<II", data, record)
        contents_offset, contents_length = struct.unpack_from("<II", data, record + 8)
        name = bytes(data[payload + name_offset : payload + name_offset + name_length])
        records.append((name, payload + contents_offset, contents_length, record))
    return records, entry_id


def patch_copy(source: Path, output: Path, patches: tuple[tuple[bytes, bytes], ...]) -> None:
    shutil.copy2(source, output)
    os.chmod(output, output.stat().st_mode | 0o111)
    with output.open("r+b") as handle, mmap.mmap(handle.fileno(), 0) as data:
        kind = executable_kind(data)
        modules, _ = module_records(data, kind)
        modified: dict[int, bytes] = {}
        for before, replacement in patches:
            hits = []
            for index, (_, source_start, source_length, _) in enumerate(modules):
                embedded = modified.get(index)
                if embedded is None:
                    embedded = bytes(data[source_start : source_start + source_length])
                count = embedded.count(before)
                if count:
                    hits.append((index, count))
            count = sum(item[1] for item in hits)
            if count != 1 or len(hits) != 1:
                raise ValueError(f"expected one occurrence of {before!r}, found {count}")
            index = hits[0][0]
            _, source_start, source_length, _ = modules[index]
            embedded = modified.get(index)
            if embedded is None:
                embedded = bytes(data[source_start : source_start + source_length])
            modified[index] = embedded.replace(before, replacement, 1)
        for index, embedded in modified.items():
            name, source_start, source_length, record = modules[index]
            source_end = source_start + source_length
            if len(embedded) > source_length:
                raise ValueError(
                    f"patched module {name!r} exceeds its Bun span by "
                    f"{len(embedded) - source_length} bytes"
                )
            embedded += b" " * (source_length - len(embedded))
            data[source_start:source_end] = embedded
            struct.pack_into("<II", data, record + 24, 0, 0)
        data.flush()


def sign_macos(path: Path, entitlements: Path) -> None:
    rcodesign = shutil.which("rcodesign")
    if rcodesign is None:
        raise RuntimeError(
            "rcodesign 0.29.0 is required for reproducible macOS patch signing; "
            "install it with: cargo install apple-codesign --version 0.29.0 --locked"
        )
    version = subprocess.run(
        [rcodesign, "--version"], check=True, capture_output=True, text=True
    ).stdout.strip()
    if version != f"apple-codesign {RCODESIGN_VERSION}":
        raise RuntimeError(
            f"rcodesign {RCODESIGN_VERSION} is required, found {version!r}"
        )
    subprocess.run(
        [
            rcodesign,
            "--config-file",
            "/dev/null",
            "sign",
            "--binary-identifier",
            "com.anthropic.claude-code",
            "--code-signature-flags",
            "runtime",
            "--entitlements-xml-file",
            str(entitlements),
            str(path),
        ],
        check=True,
    )


def verify_macos_signature(path: Path) -> None:
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(path)], check=True)
