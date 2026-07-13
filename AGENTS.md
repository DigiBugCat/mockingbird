# Mockingbird contributor notes

Mockingbird is a source-only, reproducible local distribution. Never commit
runtime configuration, API keys, OAuth JSON, logs, generated launchers, or
official/patched Claude executables.

All mutable state belongs in `${XDG_STATE_HOME:-~/.local/state}/mockingbird`
(or the path set by `MOCKINGBIRD_RUNTIME`). Keep native Claude traffic on
Claude Code's first-party transport; only raw custom model IDs may use the
loopback CLIProxy transport.

Before publishing, run `./bin/mockingbird verify` and `./bin/mockingbird build`.
Provider-backed smoke tests are opt-in because they can consume subscription
usage.
