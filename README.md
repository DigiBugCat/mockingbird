# Mockingbird

Mockingbird freezes Claude Code at 2.1.207 and adds a local, isolated custom
model path backed by CLIProxyAPI. Native Claude models, Anthropic login,
claude.ai connectors, and account features continue to use Claude Code's
unchanged first-party transport.

The custom picker contains:

| Model | Best for | Effort | Default | Tier |
| --- | --- | --- | --- | --- |
| `gpt-5.6-luna` | Bounded, repeatable, high-volume work | low, medium, high, xhigh, max | medium | priority |
| `gpt-5.6-terra` | Everyday coding, debugging, and tool use | low, medium, high, xhigh, max | medium | priority |
| `gpt-5.6-sol` | Complex, ambiguous, or polished high-value work | low, medium, high, xhigh, max | medium | priority |
| `grok-4.5` | Fast multi-step engineering and agentic tool use | low, medium, high | high | provider default |

`/model` selects the main-session model. Agent model fields accept any of the
same IDs, and built-in Explore inherits a custom GPT/Grok parent. GPT priority
service is applied independently of the selected effort, including internal
compaction traffic. Ultracode remains Claude Code's xhigh-plus-delegation
workflow.

The patched CLI adds a neutral model-routing ladder to the same shared
environment guidance used by the main session and subagents. It describes
Claude, GPT-5.6, and Grok by workload without changing any model's personality.

GPT sessions keep Codex's 372k nominal / 353.4k effective context contract and
begin automatic compaction at 334.8k. Claude's compaction request is bridged
through Codex's unary `/responses/compact` endpoint first, then the compacted
history is summarized through normal `/responses`; Claude still stores a plain
text summary, so later switching to a native Claude model remains safe.

Grok 4.5 exposes its 500k window and follows xAI's model-specific 80% policy,
starting automatic compaction at 400k. With xAI OAuth, the compact leg uses the
official `api.x.ai` endpoint and replays its opaque result through the ordinary
Grok Build inference path for Claude's plaintext summary. The normal response
leg is explicitly pinned to Grok 4.5 instead of the proxy's default model. If
native API compaction is unavailable for the account, Mockingbird falls back to
the ordinary plaintext-summary path while the request is still safely inside
the 500k window. xAI determines whether API compaction is separately metered.

## Requirements

- Linux x86-64
- Python 3.11+
- Docker with Compose v2
- an official local Claude Code 2.1.207 installation
- authorization to patch and run the software under the applicable licenses
  and law

No Claude executable, OAuth credential, API key, or runtime log is included in
this repository.

Mockingbird is distributed as source and patch machinery only. It does not
publish a Claude executable, patched CLIProxyAPI binary, Docker image, package,
or release attachment. The Compose service is built locally from the pinned
upstream commit and has `pull_policy: never`.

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
locally, verifies the deterministic output hash, atomically installs
`claude-mockingbird` even while an older process is running, and keeps the
untouched input available as `claude-official`. The normal
`claude` command points to the Mockingbird launcher. Start a new Claude session
after installing a new patch because running processes retain their old code.

Mockingbird intentionally does not download Claude Code. With the native Linux
installer layout it reads the user's existing
`~/.local/share/claude/versions/2.1.207`; an alternate official location can be
passed as `./bin/mockingbird install-claude SOURCE`. Only the exact pinned
2.1.207 SHA-256 is accepted.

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
runs the Go tests (including all 30 GPT model/protocol/effort priority
combinations and both native compaction bridges), and compiles the pinned
server. Neither step makes a provider request.

See [claude/README.md](claude/README.md) for the bytecode patch contract and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream licensing.
