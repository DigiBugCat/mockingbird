# Third-party notices

Mockingbird builds a patched copy of
[router-for-me/CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) at
commit `17a65ee5470fbaf0e22fc219381e6a4ae9e07624`. CLIProxyAPI is distributed under
the MIT License. The upstream `LICENSE` file is copied into the built image at
`/licenses/CLIProxyAPI-LICENSE`.

Claude Code is an Anthropic product. Mockingbird does not distribute Claude
Code or a patched Claude executable. Its patcher accepts only a locally
installed official Claude Code 2.1.259 executable for Linux x86-64 or macOS
Apple Silicon with the pinned platform-specific SHA-256. Unknown hashes,
versions, architectures, and platforms are rejected.
Users are responsible for complying with applicable licenses and law.
Running a patched client may be observable to Anthropic or other providers.
Mockingbird does not attempt to evade detection or claim that patched use is
indistinguishable from the official client.

The Mockingbird MIT license covers original Mockingbird code only. It does not
grant rights to Claude Code, provider services, provider model output, or other
third-party material. Mockingbird is not affiliated with or endorsed by
Anthropic, OpenAI, xAI, or Router-For.ME.

## CLIProxyAPI license

MIT License

Copyright (c) 2025-2005.9 Luis Pater
Copyright (c) 2025.9-present Router-For.ME

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
