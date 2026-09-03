# Mockingbird

Mockingbird freezes Claude Code at 2.1.259 and adds a local, isolated custom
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
| `gpt-5.6-luna` | Bounded, repeatable, high-volume work | none, low, medium, high, xhigh, max | medium | priority |
| `gpt-5.6-sol` | Complex, ambiguous, or polished high-value work | none, low, medium, high, xhigh, max | medium | priority |
| `grok-4.5` | Fast multi-step engineering and agentic tool use | none, low, medium, high | high | provider default |

`/model` selects the main-session model. Agent model fields accept any of the
same IDs. Built-in Explore is pinned to GPT-5.6 Luna at `max`; Terra is excluded
from the catalog and priority policy. GPT priority
service is applied independently of the selected effort, including internal
compaction traffic. Ultracode remains Claude Code's xhigh-plus-delegation
workflow.

The patched CLI adds a neutral model-routing ladder to the same shared
environment guidance used by the main session and subagents. It describes
Claude, GPT-5.6, and Grok by workload without changing any model's personality.

Native Claude routing includes Claude Opus 5 (`claude-opus-5`) and the `opus`
alias. These continue to use Claude Code's first-party Anthropic transport,
stored login, account limits, and model capability metadata; they never pass
through Mockingbird's custom-model proxy.

GPT sessions expose a fixed 500k input window. The proxy reports an
`auto_compact_window` of 495.8k after Codex's 4.2k reserve, and Claude Code then
subtracts its 33k output/compaction reserve for a 462.8k effective trigger.
Claude's compaction request is bridged
through Codex's unary `/responses/compact` endpoint first, then the compacted
history is summarized through normal `/responses`; Claude still stores a plain
text summary, so later switching to a native Claude model remains safe.

Grok 4.5 exposes its 500k window and follows xAI's model-specific 80% policy.
The proxy reports a fixed 433k `auto_compact_window`, which lands on xAI's 400k
threshold after Claude Code's same 33k reserve. With xAI OAuth, the compact leg uses the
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
- an official local Claude Code 2.1.259 installation for the current platform
- `rcodesign` 0.29.0 on macOS
  (`cargo install apple-codesign --version 0.29.0 --locked`)
- authorization to patch and run the software under the applicable licenses
  and law

## Support matrix

| Host | Architecture | Claude Code | Executable patch | Patched-copy signature | Status |
| --- | --- | --- | --- | --- | --- |
| macOS | Apple Silicon (`arm64`) | 2.1.259 | Mach-O `__BUN,__bun` section | `rcodesign` 0.29.0 ad-hoc, hardened runtime, exact Bun entitlements | Supported and deterministically verified |
| Linux | x86-64 | 2.1.259 | ELF64 `.bun` section | No re-signing required | Supported and deterministically verified |
| Linux | ARM64 | — | — | — | Unsupported; fails closed |
| macOS | Intel (`x86-64`) | — | — | — | Unsupported; fails closed |
| Windows | Any | — | — | — | Unsupported; fails closed |

Each supported platform has an independent official-input hash, 43-anchor
multi-module patch table, deterministic output hash, and structural verifier. See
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
signature. Mockingbird re-signs only the copied executable with a deterministic
`rcodesign` 0.29.0 ad-hoc signature, preserving the hardened-runtime and
JIT-related entitlements needed by Bun, then verifies that signature before
installation. The untouched
`claude-official` executable retains Anthropic's original signature.

Mockingbird intentionally does not download Claude Code. On both supported
platforms it reads the user's existing
`~/.local/share/claude/versions/2.1.259`. An alternate official location can be
passed as `./bin/mockingbird install-claude SOURCE`. Only the exact pinned
2.1.259 SHA-256 for the detected platform is accepted.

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
./bin/mockingbird doctor
./bin/mockingbird uninstall-claude
```

The proxy binds only to `127.0.0.1:8317`; remote management and the control
panel are disabled. `DISABLE_UPDATES=1` in the generated launcher keeps Claude
Code on the pinned build.

`doctor` reports loopback proxy health, then opens a TCP connection from the
running proxy container to port 443 on `chatgpt.com` and `api.x.ai`. It reads no
credentials, sends no HTTP request, and makes no provider inference request.
Each connection attempt is bounded inside the container, and the complete
Docker command has a 20-second caller-side deadline so a wedged Docker daemon
returns a clear nonzero result instead of hanging indefinitely. This outbound
diagnostic is intentionally separate from the container healthcheck: a provider
or internet outage should not restart an otherwise healthy local proxy.

## Verification

```bash
./bin/mockingbird verify
./bin/mockingbird build
```

`verify` runs the source/runtime boundary tests, validates the Compose model,
and rebuilds the Claude patch in a temporary directory when the official input
is installed. When the proxy is live it also asserts the exact three-model raw
catalog. The Docker build applies the CLIProxy patch with `git apply --check`,
runs the Go tests (covering model-alias canonicalization, raw-ID catalog
headers, derived compaction windows, response-model normalization, and both the
Codex and xAI native compaction bridges), and compiles the pinned
server. Neither step makes a provider request.

Release certification requires both official platform inputs:

```bash
./bin/release-check \
  /path/to/official/claude-2.1.259-darwin-arm64 \
  /path/to/official/claude-2.1.259-linux-x64
```

The aggregate command runs on an Apple-silicon Mac because macOS verification
requires Apple's `codesign`. It runs the complete source suite, patches and
verifies each platform twice to prove deterministic output, requires every
official and patched SHA-256, reruns the macOS patch through `mockingbird
verify`, and builds and tests CLIProxyAPI. GitHub Actions separately runs the
same artifact contract and executable startup check on native Linux x86-64 and
macOS arm64 runners. Official and patched executables remain ephemeral and are
never committed or uploaded as workflow artifacts.

| Release gate | Linux x86-64 | macOS arm64 | Provider usage |
| --- | --- | --- | --- |
| Source, lifecycle, security, and version-contract tests | Required | Required | None |
| Official-input hash and 43 exact patch anchors | Required | Required | None |
| Deterministic output hash and structural verifier | Required | Required | None |
| Native executable startup | Required | Required | None |
| GPT-5.6 Sol `none`-effort end-to-end response | Required before release | Required before release | Consumes subscription usage |
| CLIProxyAPI Go tests and image build | Required once per source commit | Required once per source commit | None |

Before publishing a release, run one opt-in end-to-end request through a custom
model as well. This exercises the lazily evaluated model schema and actual
loopback transport that structural verification cannot reach. It consumes
provider subscription usage:

```bash
MOCKINGBIRD_ALLOW_PROVIDER_SMOKE=1 python3 scripts/provider_smoke.py
```

The smoke runner explicitly selects `--effort none`, makes one timeout-bounded
Claude invocation, and performs no script-level retries. It requires the exact
response text and `gpt-5.6-sol` in reported model usage, and prints only a
sanitized attestation rather than raw provider output. The upstream client or
proxy may perform its own transport retry; the runner does not claim visibility
into that internal behavior.

See [claude/README.md](claude/README.md) for the bytecode patch contract and
[RELEASE_EVIDENCE.md](RELEASE_EVIDENCE.md) for the sanitized certification
record. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream licensing.

`install-claude` atomically replaces the patched executable on disk. Any
Claude process that was already running keeps its previously mapped executable
inode and must be exited and relaunched before it can use the new patch.

## Changelog

### 0.2.6 — 2026-09-03

- Ported the full custom transport and capability patch, including explicit
  `none` effort, to Claude Code 2.1.259 on Linux x86-64 and macOS Apple
  Silicon. This was a semantic re-derivation against each platform's new
  minified Bun graph, not a version or identifier bump. Linux's official and
  deterministic patched SHA-256 values are
  `f7dd62ae415378018cd21dd950eb3bac174ab085830304d3b8b098146bfd47b6`
  and `ccb2f2aac65be9b220af53d05466bc9902708d5ff11b4418f521844218011234`;
  macOS's are
  `884baa38fe1a624be25c4a91568bf5a08b5cf4e7d7acf29b7760e3525d964898`
  and `017a1d509561cfb949e2af8defa5aad84badf69333e83a1341ad97c3b6533e09`.
- Preserved native Claude first-party transport, isolated custom-model
  transport, raw-ID discovery, capability metadata, and the explicit disabled-
  thinking behavior for `none`. The CLIProxy bridge now requires the exact
  `claude-cli/2.1.259` user-agent contract.
- Linux deterministic double patching, structural verification, amd64 Ubuntu
  startup (`2.1.259m`) and controlled GPT-5.6 Sol `none` request shaping pass.
  The 38-test source/full suite
  passes with both pinned artifacts on Apple Silicon and under a
  `linux/amd64` container, with no skips. The final bounded provider-backed
  GPT-5.6 Sol smoke passed with `--effort none`, the exact expected result,
  positive token usage, and no script-level retry.

### 0.2.2 — 2026-07-26

- Upgraded both supported client artifacts and the CLIProxy user agent to
  Claude Code 2.1.220 and moved the proxy image to the distinct
  `7.2.71-custom.10` tag. The port was a pure identifier remap; no proxy patch
  logic changed. Every replacement identifier was re-derived from the 2.1.220
  binaries rather than carried over by name, because the minifier reuses names
  across releases for unrelated functions. The new image tag prevents `up`
  from reusing a same-tag 2.1.219 bridge with the wrong exact user-agent gate.
- Added a capability-aware `none` effort level. Models that support disabled
  thinking expose it through `--effort`, `/effort`, and the six-position
  slider, and Workflow `agent()` calls document it as an explicit option;
  models such as Fable 5 that require thinking omit it and reject a forced
  `none` locally before any provider request. Selecting it sends an explicit
  disabled-thinking signal and omits `output_config` entirely.
  Upstream resolves effort and thinking independently, so it can emit
  `thinking:{type:"disabled"}` alongside `output_config.effort:"xhigh"`, which
  Claude Opus 5 rejects with a 400. The loopback bridge preserves the disabled
  signal as provider-native `reasoning.effort:"none"` instead of falling back
  to its normal medium default.
- Corrected Workflow subagent token accounting to call the message-history
  usage aggregator rather than an unrelated model-name threshold helper. The
  wrong minified identifier allowed the provider response to succeed, then
  crashed finalization at `toLowerCase()` before writing the journal result.

### 0.2.1 — 2026-07-24

- Upgraded both supported client artifacts and the CLIProxy user agent to
  Claude Code 2.1.219.
- Added and manually verified first-party Claude Opus 5 support using the exact
  `claude-opus-5` model ID, including its 1M context window, active 64k output
  limit, and embedded 128k upper-output contract.
- Preserved first-party routing for every `claude-*` model ID and the native
  `sonnet`, `opus`, `haiku`, and `fable` aliases, so future Claude model IDs do
  not fall through to the custom-model proxy.

### 0.2.0 — 2026-07-23

- Upgraded both supported client artifacts and the CLIProxy user agent to
  Claude Code 2.1.218.
- Added native macOS Apple Silicon patching with deterministic Mach-O parsing,
  pinned `rcodesign` 0.29.0 ad-hoc hardened-runtime signing, exact entitlement
  checks, and rollback to the untouched Anthropic executable.
- Added automatic Linux x86-64 versus macOS arm64 contract selection with
  independent official and patched hashes.
- Updated the CLIProxy bridge to `7.2.71-custom.9`, including the pinned 2.1.218
  client user agent, response-model normalization, and expanded translator
  tests.
- Added the bounded `doctor` health and provider-egress diagnostic.
- Added native Linux and macOS artifact certification in GitHub Actions, a
  strict local two-platform release command, deterministic double-patch checks,
  foreign-platform schema rejection, live three-model catalog validation, and
  version-generic binary exclusions.

Earlier releases are available in the repository's Git tags.

## License and security

Original Mockingbird code is available under the [MIT License](LICENSE).
Third-party software and services retain their own terms and licenses. Report
vulnerabilities through the process in [SECURITY.md](SECURITY.md).
