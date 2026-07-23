# Release evidence

This file records sanitized release attestations only. Raw provider responses,
credentials, runtime configuration, logs, and official or patched executables
must never be committed.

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
  validation, and live four-model catalog contract.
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
