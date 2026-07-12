# Claude Code 2.1.207 selective custom-model patch

Mockingbird patches a local copy of Claude Code's embedded Bun entry module. It
does not distribute either the official or patched executable.

- Native `claude-*` models and the `sonnet`, `opus`, `haiku`, and `fable`
  aliases use Claude Code's original Anthropic URL and stored login.
- Every other model ID uses `CLAUDE_CODE_CUSTOM_MODEL_BASE_URL` and
  `CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN`.
- Custom model and capability discovery request raw model IDs, so context,
  output, and default-effort metadata attach to the actual selected model.
- `ANTHROPIC_BASE_URL` is not set; claude.ai connectors and account features
  remain on the first-party path.
- Agent model fields accept configured raw IDs. Built-in Explore inherits GPT
  and Grok parents while retaining native Claude-family behavior.
- The trusted local `server:duck-agents` development channel is auto-consented
  only when it is the sole requested development channel.

Pinned official input:

```text
version: 2.1.207 Linux x86-64
sha256: 85e7e988a392d859f90802ca21fb26e89d3c9ab527f5ed0b08df3955e34d5c83
```

Deterministic patched output:

```text
sha256: 0e831e65aae5fb1ad734395ab7f22d8c1e84ce081a344c1f2129ce1cb92865c3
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
