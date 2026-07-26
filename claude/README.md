# Claude Code 2.1.219 selective custom-model patch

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
version: 2.1.219 Linux x86-64
sha256: 22cfd6f5b3061c0391ba84e9cf8c9deaa37783aac18b004d42ec061e98f00691

version: 2.1.219 macOS arm64
sha256: a8e806faaefac53c7a0f26523d8a45c60dbef3407b14ef990c75765d08febc82
```

Deterministic patched outputs:

```text
Linux x86-64: 19edf6c0389647484e94b9b1ef7f12ca67a0c6d210b80bad4c1ad813272fd865
macOS arm64: 06edbe98bbc42efd6f64cc333ec027aa17fcf257a231af9a394d7f550077cbfc
```

Rebuild and verify directly:

```bash
python3 patch_claude_2_1_219_selective.py \
  ~/.local/share/claude/versions/2.1.219 \
  /tmp/claude-2.1.219-mockingbird
python3 verify_claude_2_1_219_selective.py \
  /tmp/claude-2.1.219-mockingbird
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
