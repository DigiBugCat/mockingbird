# Claude Code 2.1.207 selective custom-model patch

Mockingbird patches a local copy of Claude Code's embedded Bun entry module. It
does not distribute either the official or patched executable.

The repository and its releases contain only source patch machinery. The
installer consumes the user's existing official executable, accepts only the
pinned version/hash below, and writes the patched copy on that machine.

- Native `claude-*` models and the `sonnet`, `opus`, `haiku`, and `fable`
  aliases use Claude Code's original Anthropic URL and stored login.
- Every other model ID uses `CLAUDE_CODE_CUSTOM_MODEL_BASE_URL` and
  `CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN`.
- Custom model and capability discovery request raw model IDs, so context,
  output, default-effort, and auto-compaction metadata attach to the actual
  selected model.
- GPT models use the context limit currently advertised by the Codex model
  registry (272k during the temporary rollback, 372k when restored). Their
  auto-compaction window is derived from that live limit, so Claude Code adapts
  without a Mockingbird release. The advertised 128k output value remains a
  ceiling rather than becoming every request's default.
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

Pinned official input:

```text
version: 2.1.207 Linux x86-64
sha256: 85e7e988a392d859f90802ca21fb26e89d3c9ab527f5ed0b08df3955e34d5c83
```

Deterministic patched output:

```text
sha256: f450dfdd748816f438d1924580afaed1ac15287c66e7fc10e84d072e608bae28
```

Rebuild and verify directly:

```bash
python3 patch_claude_2_1_207_selective.py \
  ~/.local/share/claude/versions/2.1.207 \
  /tmp/claude-2.1.207-mockingbird
python3 verify_claude_2_1_207_selective.py \
  /tmp/claude-2.1.207-mockingbird
```

The patcher first requires the exact official input hash and the verifier then
requires the exact output hash plus all routing markers and a cleared entry
bytecode span. `../bin/mockingbird install-claude` performs this process and
installs a launcher that reads its token from a mode-0600 runtime env file.
