# Claude Code selective custom-model patch

Mockingbird patches a local copy of Claude Code's embedded Bun entry module. It
does not distribute either the official or patched executable.

## 2.1.259 (current, Linux x86-64 and macOS arm64)

`versions.env` pins `CLAUDE_CODE_VERSION=2.1.259`. The port was semantically
re-derived from Anthropic's official Linux x86-64 and macOS arm64 executables.
It is not a blind version replacement or a transplant of minified identifiers
from 2.1.220 or 2.1.223: those identifiers are build-local and can silently
refer to unrelated functions in a newer Bun graph.

The 43 exact patch anchors preserve the complete Mockingbird contract across
Claude Code's new chunked Bun module graph:

- Native `claude-*` models and the `sonnet`, `opus`, `haiku`, and `fable`
  aliases retain Claude Code's first-party URL, authentication, and capability
  behavior.
- Raw custom model IDs use only `CLAUDE_CODE_CUSTOM_MODEL_BASE_URL` and
  `CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN`; gateway discovery uses that same
  isolated transport and requests raw IDs.
- Custom catalog context, output, default-effort, effort-level, and auto-compaction metadata
  remain attached to the selected raw model, and the concurrency and neutral
  model-routing patches remain present.
- Built-in Explore uses `gpt-5.6-luna` with `max` effort; Terra remains absent
  from Mockingbird's exposed catalog.
- `none` is retained in the custom-model capability path and request shaping.
  GPT models send `thinking:{type:"disabled"}` and omit `output_config`.
- `--version` reports `2.1.259m`, making a patched copy identifiable without
  changing the upstream version constant used by internal parsers.

Pinned artifact contracts:

```text
Linux x86-64 official: f7dd62ae415378018cd21dd950eb3bac174ab085830304d3b8b098146bfd47b6
Linux x86-64 patched:  ccb2f2aac65be9b220af53d05466bc9902708d5ff11b4418f521844218011234
macOS arm64 official:  884baa38fe1a624be25c4a91568bf5a08b5cf4e7d7acf29b7760e3525d964898
macOS arm64 patched:   017a1d509561cfb949e2af8defa5aad84badf69333e83a1341ad97c3b6533e09
```

The macOS output hash includes deterministic ad-hoc signing with `rcodesign`
0.29.0. Its verification requires a valid hardened-runtime signature and an
exact match for the checked-in Bun JIT, library-validation, Apple Events, and
audio-input entitlements. Both platforms require the exact output hash, all
structural routing markers, and cleared bytecode spans for every patched module.

Rebuild and verify directly on either supported platform:

```bash
python3 patch_claude_2_1_259_selective.py \
  ~/.local/share/claude/versions/2.1.259 \
  /tmp/claude-2.1.259-mockingbird
python3 verify_claude_2_1_259_selective.py \
  /tmp/claude-2.1.259-mockingbird
```

The patcher detects ELF x86-64 or thin Mach-O arm64, requires that platform's
exact official input hash, and applies its independently derived 43-anchor
table. The verifier selects the matching deterministic output and structural
contract. The 2.1.220 machinery below remains historical reference only; it is
not the current release target.

---

## 2.1.220 (reference)

Mockingbird patches a local copy of Claude Code's embedded Bun entry module. It
does not distribute either the official or patched executable.

The repository and its releases contain only source patch machinery. The
installer consumes the user's existing official executable, accepts only the
pinned version/hash below, and writes the patched copy on that machine.

- Native `claude-*` models and the `sonnet`, `opus`, `haiku`, and `fable`
  aliases use Claude Code's original Anthropic URL and stored login.
- Claude Opus 5 (`claude-opus-5`) is present in the pinned client and remains
  on that native first-party path, with its 1M context window and 64k default /
  128k upper output-token contract preserved.
- Every other model ID uses `CLAUDE_CODE_CUSTOM_MODEL_BASE_URL` and
  `CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN`.
- Custom model and capability discovery request raw model IDs, so context,
  output, default-effort, and auto-compaction metadata attach to the actual
  selected model.
- GPT models use the context limit currently advertised by the Codex model
  registry, which reports 372k as of 2026-07-25. Their auto-compaction window is
  derived from that live limit (limit minus Codex's 4.2k reserve), so Claude Code
  adapts without a Mockingbird release. The verifier accepts either 272k or 372k
  because the provider has moved between them. The advertised 128k output value
  remains a ceiling rather than becoming every request's default.
- Grok 4.5 retains its 500k context and starts compaction at xAI's 400k
  model-specific watermark. Its OAuth compact leg uses the official xAI API,
  then the opaque result is summarized through the Grok Build inference path;
  failed native compaction falls back to the direct plaintext-summary path.
- `ANTHROPIC_BASE_URL` is not set; claude.ai connectors and account features
  remain on the first-party path.
- Agent model fields accept configured raw IDs. Built-in Explore inherits GPT
  and Grok parents while retaining native Claude-family behavior.
- Main sessions and subagents receive the same compact workload-routing ladder
  for native Claude, GPT-5.6, and Grok 4.5 models.
- Development-channel consent remains interactive by default. A user may opt
  into trusting locally developed channels by setting
  `CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1`; downloaded channels should
  never be run with this setting.

Pinned official inputs:

```text
version: 2.1.220 Linux x86-64
sha256: 674f61f20ff306f3100cf9200e4c36c4b70278b5bef2884549819b942a89c863

version: 2.1.220 macOS arm64
sha256: 8addc857f3fe64d5a0368af9ee50321b50afb4a6918ba3ef018ab84f5dbbe081
```

Deterministic patched outputs:

```text
Linux x86-64: f9815732bd85b92c8dfa19e99aaab4cde9768c7c02902d5eb9c4a175a0fe396a
macOS arm64: 351f89f1a449517e345d471f64851fb698d5b90cfe76cead180eb633bc79eee1
```

Rebuild and verify directly:

```bash
python3 patch_claude_2_1_220_selective.py \
  ~/.local/share/claude/versions/2.1.220 \
  /tmp/claude-2.1.220-mockingbird
python3 verify_claude_2_1_220_selective.py \
  /tmp/claude-2.1.220-mockingbird
```

The patcher detects ELF x86-64 or thin Mach-O arm64, requires that platform's
exact official input hash, and then applies its platform-specific minified
source anchors. The verifier requires the exact output hash plus all routing
markers and a cleared entry bytecode span.

On macOS, patching invalidates Anthropic's Developer ID signature. Pinned
`rcodesign` 0.29.0 deterministically ad-hoc signs the copy with hardened
runtime enabled and the checked-in Bun JIT, library-validation, Apple Events,
and audio-input entitlements. Verification requires a strict valid signature
and an exact entitlement match. The official input is never modified and
retains its Anthropic signature.

`../bin/mockingbird install-claude` performs this process and installs a
launcher that reads its token from a mode-0600 runtime env file.
