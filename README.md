# Mockingbird

Mockingbird freezes Claude Code at 2.1.207 and adds a local, isolated custom
model path backed by CLIProxyAPI. Native Claude models, Anthropic login,
claude.ai connectors, and account features continue to use Claude Code's
unchanged first-party transport.

The custom picker contains:

| Model | Effort | Default | Tier |
| --- | --- | --- | --- |
| `gpt-5.6-luna` | low, medium, high, xhigh, max | medium | priority |
| `gpt-5.6-sol` | low, medium, high, xhigh, max | medium | priority |
| `gpt-5.6-terra` | low, medium, high, xhigh, max | medium | priority |
| `grok-4.5` | low, medium, high | high | provider default |

`/model` selects the main-session model. Agent model fields accept any of the
same IDs, and built-in Explore inherits a custom GPT/Grok parent. GPT priority
service is applied independently of the selected effort, including internal
compaction traffic. Ultracode remains Claude Code's xhigh-plus-delegation
workflow.

## Requirements

- Linux x86-64
- Python 3.11+
- Docker with Compose v2
- an official local Claude Code 2.1.207 installation
- authorization to patch and run the software under the applicable licenses
  and law

No Claude executable, OAuth credential, API key, or runtime log is included in
this repository.

The optional Aviary diagnostics door additionally expects `uv` and a sibling
`../../lib/aviary-sdk` checkout. The proxy and Claude launcher do not depend on
that service.

## Install

From `~/aviary/birds/mockingbird`:

```bash
./bin/mockingbird init
./bin/mockingbird build
./bin/mockingbird auth codex
./bin/mockingbird auth xai
./bin/mockingbird up
./bin/mockingbird install-claude
./bin/mockingbird status
```

`init` is idempotent. It creates a random loopback API key and a launcher env
file with mode 0600 under `~/aviary/runtime/cliproxyapi`; OAuth credentials stay
in that runtime directory. Existing credentials and API keys are preserved,
while the owned proxy policy is reconciled to the checked-in template.

`install-claude` hash-gates the official binary, produces the patched binary
locally, verifies the deterministic output hash, installs `claude-mockingbird`,
and keeps the untouched input available as `claude-official`. The normal
`claude` command points to the Mockingbird launcher. Start a new Claude session
after installing a new patch because running processes retain their old code.

Codex auth uses the device flow. xAI auth prints the no-browser OAuth flow from
inside the one-shot container. Re-run either command whenever that provider's
credential needs refreshing.

## Lifecycle

```bash
./bin/mockingbird up
./bin/mockingbird down
./bin/mockingbird restart
./bin/mockingbird logs
./bin/mockingbird status
```

The proxy binds only to `127.0.0.1:8317`; remote management and the control
panel are disabled. `DISABLE_UPDATES=1` in the generated launcher keeps Claude
Code on the pinned build.

## Verification

```bash
./bin/mockingbird verify
./bin/mockingbird build
```

`verify` runs the source/runtime boundary tests, validates the Compose model,
and rebuilds the Claude patch in a temporary directory when the official input
is installed. When the proxy is live it also asserts the exact four-model raw
catalog. The Docker build applies the CLIProxy patch with `git apply --check`,
runs the focused Go tests (including all 30 GPT model/protocol/effort priority
combinations), and compiles the pinned server. Neither step makes a paid
provider request.

See [claude/README.md](claude/README.md) for the bytecode patch contract and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream licensing.
