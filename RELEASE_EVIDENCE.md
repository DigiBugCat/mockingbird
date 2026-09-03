# Release evidence

This file records sanitized release attestations only. Raw provider responses,
credentials, runtime configuration, logs, and official or patched executables
must never be committed.

## Mockingbird 0.2.6 release — 2026-09-03

Claude Code 2.1.259 is ported for Linux x86-64 and macOS Apple Silicon. The
platform artifact checks, aggregate source/full dual-artifact gates, and the
bounded provider-backed smoke below are complete.

| Gate | Linux x86-64 | macOS arm64 |
| --- | --- | --- |
| Official SHA-256 | `f7dd62ae415378018cd21dd950eb3bac174ab085830304d3b8b098146bfd47b6` | `884baa38fe1a624be25c4a91568bf5a08b5cf4e7d7acf29b7760e3525d964898` |
| Patched SHA-256 | `ccb2f2aac65be9b220af53d05466bc9902708d5ff11b4418f521844218011234` | `017a1d509561cfb949e2af8defa5aad84badf69333e83a1341ad97c3b6533e09` |
| 43 exact multi-module patch anchors | Pass | Pass |
| Deterministic double patch | Pass; two fresh runs were byte-identical | Pass; two fresh patch-and-sign runs were byte-identical |
| Structural verifier | Pass | Pass |
| Signature and exact entitlements | Not applicable | Pass with `rcodesign` 0.29.0 |
| Patched version marker / startup | Pass in an amd64 Ubuntu container; `--version` reports `2.1.259m` | Pass; `--version` reports `2.1.259m` |
| Controlled loopback request shaping | GPT-5.6 Sol `none` pass | GPT-5.6 Sol `none` pass |
| Aggregate source/full dual-artifact gates | Pass; 38 tests in a `linux/amd64` container, no skips | Pass; 38 tests with both pinned artifacts, no skips |
| Provider-backed smoke | Not separately run; shared proxy path certified on macOS | Pass; GPT-5.6 Sol with `--effort none`, exact result, positive token usage, no script retry |

Both official inputs report 2.1.259 and match their pinned platform hashes.
Two independent patches from each official source produced the corresponding
pinned output hash; the macOS runs included deterministic `rcodesign` 0.29.0
signing. Both structural verifiers passed the native-versus-custom transport
markers, raw-ID discovery, and cleared bytecode spans for all patched modules; macOS also
passed strict signature validation and exact entitlement comparison. Both
platforms passed the `none`-effort capability guard.

This was a semantic re-derivation, not an identifier bump. The port locates the
2.1.259 model discovery, request construction, authentication, capability,
context, effort, picker, Workflow documentation, and version-rendering behavior
before defining its exact byte replacements. Minifier-local names from an older
release are not treated as stable interfaces.

The patch preserves native Claude traffic on Claude Code's first-party URL and
stored login. Only raw custom model IDs use Mockingbird's custom URL and token;
custom gateway discovery remains on that isolated path and requests raw IDs.
The CLIProxy bridge gates its Claude compatibility behavior on the exact
`claude-cli/2.1.259` user-agent, rejecting adjacent-version and prefix-collision
values instead of silently applying the wrong client contract.

The explicit `none` effort remains part of both 2.1.259 patches. Against a
controlled loopback endpoint, GPT-5.6 Sol on each platform produced a request
containing `thinking:{type:"disabled"}` and no `output_config`. These checks
validate client request shaping without provider usage. The final opt-in
macOS smoke then returned the exact `MOCKINGBIRD_SOL_OK` marker, reported a
`gpt-5.6-sol` model-usage entry with positive token usage, and completed with
`--effort none` and no script-level retry.

The complete 38-test source and artifact suite passed with both pinned inputs
on Apple Silicon with no skips. The same suite then passed with no skips in a
`linux/amd64` Python 3.11 container using the pinned Linux input. This
covered deterministic patching, structural verification, executable startup,
installation behavior, request shaping, and the two-platform release contract.

## Mockingbird 0.2.2 — 2026-07-26

Claude Code 2.1.220 was ported against Anthropic's official release inputs for
both supported platforms. A `none` effort level and a patched-build
version marker were added.

| Gate | Linux x86-64 | macOS arm64 |
| --- | --- | --- |
| Official SHA-256 | `674f61f20ff306f3100cf9200e4c36c4b70278b5bef2884549819b942a89c863` | `8addc857f3fe64d5a0368af9ee50321b50afb4a6918ba3ef018ab84f5dbbe081` |
| Patched SHA-256 | `f9815732bd85b92c8dfa19e99aaab4cde9768c7c02902d5eb9c4a175a0fe396a` | `351f89f1a449517e345d471f64851fb698d5b90cfe76cead180eb633bc79eee1` |
| 54 exact patch anchors | Pass | Pass |
| Deterministic double patch | Pass | Pass |
| Structural verifier | Pass | Pass |
| Signature and exact entitlements | Not applicable | Pass with `rcodesign` 0.29.0 |
| Executable startup | Pass in an amd64 Ubuntu 24.04 container | Pass natively on Apple silicon |
| Claude Opus 5 exact-response smoke | Not run locally; native Claude credentials were not mounted into the Linux container | Pass with explicit `--effort none`, exact result, and positive model usage |
| GPT-5.6 Sol exact-response smoke | Pass with explicit `--effort none`, exact result, and positive model usage | Pass with explicit `--effort none`, exact result, and positive model usage |
| Dynamic Workflow agent dispatch | Correct usage-aggregator anchor structurally verified | Pass for inherited effort and explicit GPT-5.6 Sol `none`; result journals and positive token accounting verified |

The 2.1.219 to 2.1.220 port was a pure identifier remap: no patch logic
changed and no anchors were added or removed for the existing 28. Every
replacement identifier was re-derived structurally from the 2.1.220 binaries
rather than carried over by name, because the minifier recycles names across
releases — in 2.1.220 `XIc` is gateway discovery on Linux but the gateway
predicate on macOS, and `_er` is the auth-token helper on Linux but the
default-context value on macOS. Copying either by name would have patched the
wrong function while still applying cleanly.

Six request-shaping anchors add `none` to the effort scale, where it disables
thinking and omits `output_config` entirely. Seven schema anchors make the
level valid everywhere effort is consumed or reported, and six capability/UI
anchors hide it for models such as Fable 5 that reject disabled thinking. A
forced unsupported value fails locally before a provider request. This closes
a gap in the upstream client, which computes effort and thinking independently
and so can emit
`thinking:{type:"disabled"}` with `output_config.effort:"xhigh"` — a
combination Claude Opus 5 rejects with a 400, and one the client ships
documentation for without enforcing. The anchors route `none` through the
disabled-thinking assignment already present in the binary rather than
introducing a new one. Two additional anchors add the stable `Off`
description used by `/effort` help and set/current status messages.

Two further anchors suffix the reported version with `m`, so `--version` and
the startup banner report `2.1.220m` and a patched client is identifiable at a
glance. The version constant itself is left intact for anything that parses
it; only the two render sites change, because the constant appears 226 times
and cannot be anchored uniquely.

The port also corrects Workflow subagent usage accounting. The first 2.1.220
mapping accidentally selected the auto-tool-search character-threshold helper
(`KMd` on Linux and `rMd` on macOS), which expects a model-name string, then
called it with the assistant-message history. The provider returned the
subagent result, but finalization failed at `toLowerCase()` and never appended
the journal result. The final mapping uses the adjacent unique-usage
aggregators (`ZMd` and `aMd`) and the verifier rejects the erroneous call
sites. Workflow authoring help now advertises `none` and states that it is only
for supported models. On the installed macOS artifact, the original inherited
effort probe and an explicit `model:'gpt-5.6-sol', effort:'none'` probe each
completed with one agent done, zero errors, a journal `result:"ok"`, and
positive subagent token accounting.

The final macOS artifact was also exercised without provider usage against a
controlled loopback endpoint. `--effort none` appeared in `--help`, produced a
request for `gpt-5.6-sol` with `thinking:{type:"disabled"}`, and omitted
`output_config`. A separate Fable 5 run made no request and returned `None
effort is not supported by this model.` Its `/effort help` output omitted the
level, while GPT-5.6 Sol included it. The Fable 5 interactive slider likewise
started at `low` and rendered five base levels; it never exposed `none`.
The interactive `/effort` picker rendered `none` as its first notch, allowed it
to be selected, and reported `Set effort level to none (this session only):
Off`. This proves the CLI, picker, status, and request-shaping paths
without consuming provider subscription usage.

The final macOS and Linux artifacts then each completed the opt-in,
provider-backed GPT-5.6 Sol smoke with `--effort none`. Each invocation
required the exact `MOCKINGBIRD_SOL_OK` result, an exact `gpt-5.6-sol`
`modelUsage` entry, and positive input-plus-output token usage. The harness
made no script-level retries and printed only the sanitized attestation. A
separate macOS Claude Opus 5 invocation with `--effort none` required the exact
`MOCKINGBIRD_OPUS5_NONE_OK` result, an exact `claude-opus-5` `modelUsage`
entry, and positive input-plus-output token usage. It passed after native
Claude authentication was refreshed.

The proxy build includes a Go integration check covering both GPT-5.6 Sol and
Grok 4.5. It translates the client's explicit disabled-thinking object and
then applies the target provider's capability normalization; the final payload
must retain `reasoning.effort:"none"`. This prevents an omitted thinking field
from silently reverting to the translator's normal `medium` default.

Linux artifacts were patched and structurally verified on macOS from the
official Linux input, then executed in an amd64 Ubuntu 24.04 container, which
confirmed startup, the extended effort list, and the provider-backed GPT smoke
through the host loopback bridge. The `/effort` slider renders `none` as its
first notch. The picker does not read the effort level array; it renders a
parallel list with three geometry constants sized for five entries, all sliced
in lockstep, so the level list, triangle positions, spacers, and track width
were extended together. The five existing positions are preserved and shifted
right by the width `none` occupies, leaving the established layout unchanged.

The Bun entry span is fixed, so the added bytes were funded rather than
borrowed: two dead upstream expressions were reclaimed
(a `&&!0&&` clause and a `...!1` spread, neither of which affects evaluation),
and the Mockingbird model-routing string was compacted while keeping both model
families' ordering, every model ID, Grok's speed hint, and the accuracy caution.
That string is asserted by both the release suite and the structural verifier;
both assertions were updated deliberately as part of this change rather than
relaxed. The patched module remains within the original fixed Bun entry span.

The proxy uses the distinct `7.2.71-custom.10` image tag. Reusing the prior
`.9` tag could leave an existing 2.1.219 bridge running after `up`, which would
miss the exact 2.1.220 user-agent gate even though the source build was current.

## Mockingbird 0.2.1 — 2026-07-24

Claude Code 2.1.219 was ported against Anthropic's official release inputs for
both supported platforms.

| Gate | Linux x86-64 | macOS arm64 |
| --- | --- | --- |
| Official SHA-256 | `22cfd6f5b3061c0391ba84e9cf8c9deaa37783aac18b004d42ec061e98f00691` | `a8e806faaefac53c7a0f26523d8a45c60dbef3407b14ef990c75765d08febc82` |
| Patched SHA-256 | `19edf6c0389647484e94b9b1ef7f12ca67a0c6d210b80bad4c1ad813272fd865` | `06edbe98bbc42efd6f64cc333ec027aa17fcf257a231af9a394d7f550077cbfc` |
| Exact patch anchors | Pass | Pass |
| Deterministic double patch | Pass | Pass |
| Structural verifier | Pass | Pass |
| Signature and exact entitlements | Not applicable | Pass with `rcodesign` 0.29.0 |
| Executable startup | Pass natively on Pelican x86-64 | Pass natively on Apple silicon |
| Claude Opus 5 exact-response smoke | Pass on patched input on Pelican with `claude-opus-5`, first-party provider, 1M context, and 64k maximum output | Pass on both official and patched inputs with the same contract |
| GPT-5.6 Sol exact-response smoke | Not run | Not run |

The Claude Opus 5 smoke used one official-client invocation and two
patched-client invocations, including the native Linux artifact on Pelican. It
required the exact `MOCKINGBIRD_OPUS5_OK`, `MOCKINGBIRD_PATCHED_OPUS5_OK`, and
`PELICAN_PATCHED_OPUS5_OK` results and verified the structured `modelUsage`
entry rather than relying on model self-identification. The custom-model release
smoke remains pending because it consumes additional subscription usage.

Local certification also passed all 37 Python tests with both official
artifacts required, deterministic double patching, the macOS signature and
entitlement checks, `mockingbird verify --source`, and the complete CLIProxyAPI
Go-test and Docker build gate.

## Mockingbird 0.2.0 — 2026-07-23

Claude Code 2.1.218 was certified against Anthropic's official release
manifest for both supported platforms.

| Gate | Linux x86-64 | macOS arm64 |
| --- | --- | --- |
| Official SHA-256 | `e12071751a9336b8af1012c103358ff04ac18f9aaff4a738cff7ba5cdfaf63f2` | `71abaff59312c9a9b6a1d818365048b42e4e95cc521a823660eded3e0880d9b7` |
| Patched SHA-256 | `c62f507e04f0228793c5f22d4ca5ca56fea5a61bc198f0c4a19f0b3adbd2e7e0` | `d01d93118c521fc40321d5f67e9853242222ec94388fa0a7ea584fc5e6d36fb5` |
| 28 exact patch anchors | Pass | Pass |
| Deterministic double patch | Pass | Pass |
| Structural verifier | Pass | Pass |
| Signature and exact entitlements | Not applicable | Pass with `rcodesign` 0.29.0 |
| Executable startup | Pass in an amd64 Ubuntu 24.04 container | Pass natively on Apple silicon |
| GPT-5.6 Sol exact-response smoke | Pass, one runner invocation, no script-level retries | Pass, one runner invocation, no script-level retries |

Additional gates:

- Python release suite: 37 tests passed with both artifacts required; zero
  skips.
- `mockingbird verify`: passed the current-host artifact rebuild, Compose
  validation, and the then-current live four-model catalog contract.
- `mockingbird doctor`: local health plus bounded `chatgpt.com:443` and
  `api.x.ai:443` container egress passed without inference requests.
- CLIProxyAPI: patch applicability, targeted Go tests, runtime executor tests,
  and image build passed for `7.2.71-custom.9`.
- Source-only boundary: no provider credentials, runtime state, logs,
  launchers, archives, official executables, patched executables, container
  exports, or release attachments are included.

GitHub Actions repeats source, proxy-build, and native artifact certification
on the pushed commit. Provider-backed tests remain an explicit manual release
gate because they consume subscription usage.
