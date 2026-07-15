# Mockingbird

Mockingbird freezes Claude Code at 2.1.210 and adds a local, isolated custom
model path backed by CLIProxyAPI. Native Claude models, Anthropic login,
claude.ai connectors, and account features continue to use Claude Code's
unchanged first-party transport.

> [!WARNING]
> **Use at your own risk.** Mockingbird runs a modified, unsupported third-party
> client. It may break without notice, incur provider charges, or affect account
> access. Treat patched use as observable: the client retains Claude Code's
> [operational telemetry and error-reporting paths](https://code.claude.com/docs/en/data-usage)
> and sends normal [client/version metadata](https://code.claude.com/docs/en/llm-gateway-protocol),
> while provider logs, traffic patterns, or future integrity checks may also
> reveal modifications. Mockingbird does not attempt to hide changes or guarantee
> undetectability.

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

- Linux x86-64 or macOS Apple Silicon
- Python 3.11+
- Docker with Compose v2
- an official local Claude Code 2.1.210 installation for the current platform
- authorization to patch and run the software under the applicable licenses
  and law

## Support matrix

| Host | Architecture | Claude Code | Executable patch | Patched-copy signature | Status |
| --- | --- | --- | --- | --- | --- |
| Linux | x86-64 | 2.1.210 | ELF64 `.bun` section | No re-signing required | Supported and deterministically verified |
| macOS | Apple Silicon (`arm64`) | 2.1.210 | Mach-O `__BUN,__bun` section | Ad-hoc, hardened runtime, exact Bun entitlements | Supported, deterministically verified, and provider-smoke-tested |
| Linux | ARM64 | — | — | — | Unsupported; fails closed |
| macOS | Intel (`x86-64`) | — | — | — | Unsupported; fails closed |
| Windows | Any | — | — | — | Unsupported; fails closed |

Each supported platform has an independent official-input hash, patch anchor
table, deterministic output hash, and verifier. See
[`claude/README.md`](claude/README.md) for the exact artifact contracts.

Mockingbird is an independent interoperability project. It does not grant a
license to Claude Code or provider services, and it does not bypass provider
access controls. You are responsible for confirming that your installation,
authentication method, and use are permitted for your account and jurisdiction.
Anthropic's [official gateway documentation](https://code.claude.com/docs/en/llm-gateway)
states that routing Claude Code to non-Claude models is unsupported, so
Mockingbird operates outside the supported Claude Code configuration surface.

Mockingbird is distributed as source and patch machinery only. It does not
publish a Claude executable, patched CLIProxyAPI binary, Docker image, package,
or release attachment. The Compose service is built locally from the pinned
upstream commit and has `pull_policy: never`.

## Install

Clone the source wherever you keep local tools; this layout matches Aviary's
product convention:

```bash
mkdir -p ~/aviary/products
git clone https://github.com/DigiBugCat/mockingbird.git ~/aviary/products/mockingbird
cd ~/aviary/products/mockingbird
```

Then initialize and build locally:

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
file with mode 0600 under `${XDG_STATE_HOME:-~/.local/state}/mockingbird`; OAuth
credentials stay in that runtime directory. Existing credentials and API keys
are preserved, while the owned proxy policy is reconciled to the checked-in
template. Set `MOCKINGBIRD_RUNTIME` to use a different state directory.

Development-channel consent remains interactive by default. If you only run
channels you develop locally and accept the risk, persist the local-development
opt-in with:

```bash
MOCKINGBIRD_TRUST_LOCAL_DEVELOPMENT_CHANNELS=1 ./bin/mockingbird init
```

Do not use this opt-in for channels downloaded from the internet.
Existing installs under the exact former `~/aviary/runtime/cliproxyapi` path
are migrated once when the new state directory does not yet exist.

`install-claude` selects the current platform contract, hash-gates the official
binary, produces the patched binary locally, verifies the deterministic output
hash, and atomically installs
`claude-mockingbird` even while an older process is running, and keeps the
untouched input available as `claude-official`. The normal
`claude` command points to the Mockingbird launcher. Start a new Claude session
after installing a new patch because running processes retain their old code.
Run `./bin/mockingbird uninstall-claude` to restore the preserved launcher and
remove the deterministic patched copy.

On macOS, changing the embedded module invalidates Anthropic's Developer ID
signature. Mockingbird re-signs only the copied executable with an ad-hoc local
signature, preserving the hardened-runtime and JIT-related entitlements needed
by Bun, then verifies that signature before installation. The untouched
`claude-official` executable retains Anthropic's original signature.

Mockingbird intentionally does not download Claude Code. With the native Linux
installer layout it reads the user's existing
`~/.local/share/claude/versions/2.1.210`; the native macOS installer uses the
same layout. An alternate official location can be
passed as `./bin/mockingbird install-claude SOURCE`. Only the exact pinned
2.1.210 SHA-256 for the detected platform is accepted.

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
./bin/mockingbird uninstall-claude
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

Before publishing a release, run one opt-in end-to-end request through a custom
model as well. This exercises the lazily evaluated model schema and actual
loopback transport that structural verification cannot reach. It consumes
provider subscription usage:

```bash
claude -p --model gpt-5.6-sol --output-format json \
  'Reply with exactly MOCKINGBIRD_SOL_OK and nothing else.'
```

Require a successful result, the exact response text, and `gpt-5.6-sol` in the
reported model usage before publishing.

See [claude/README.md](claude/README.md) for the bytecode patch contract and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream licensing.

## Changelog

### 0.1.6 — 2026-07-15

- Upgraded both supported client artifacts to Claude Code 2.1.210.
- Added native macOS Apple Silicon patching with deterministic Mach-O parsing,
  ad-hoc hardened-runtime signing, exact entitlement checks, and rollback to
  the untouched Anthropic executable.
- Added automatic Linux x86-64 versus macOS arm64 contract selection with
  independent official and patched hashes.
- Updated the CLIProxy bridge to `7.2.71-custom.8`, including the pinned 2.1.210
  client user agent, response-model normalization, and expanded translator
  tests.
- Strengthened release verification with foreign-platform schema rejection,
  live four-model catalog validation, and version-generic binary exclusions.

Earlier releases are available in the repository's Git tags.

## License and security

Original Mockingbird code is available under the [MIT License](LICENSE).
Third-party software and services retain their own terms and licenses. Report
vulnerabilities through the process in [SECURITY.md](SECURITY.md).
