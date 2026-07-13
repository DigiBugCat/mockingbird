# Contributing

Mockingbird is a source-only interoperability project. Keep changes narrow,
reproducible, and safe for users who already have an official Claude Code
installation.

Before opening a pull request:

```bash
./bin/mockingbird verify
./bin/mockingbird build
```

Never commit provider credentials, runtime configuration, logs, generated
launchers, container exports, or official/patched Claude executables. Provider
smoke tests are opt-in because they may consume subscription or API usage.

Changes to the Claude patch must retain exact input/output SHA-256 gates and
must not redirect native Claude models, Anthropic login, or claude.ai account
features through the custom-model proxy.
