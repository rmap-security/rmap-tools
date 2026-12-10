# rmap-tools

Current version: **0.1.0**.

Owner-written Python tools for defensive network assessment, intended to extend
[rmap](https://github.com/rmap-security/rmap) without replacing its Rust scanner or
moving orchestration into a Python service.

This repository contains Python MCP tools, documentation, and disabled legacy
interface examples. DNS enumeration is not included in this release.
The local stdio MCP server exposes `server_info` and `http_header_review`.
The latter reviews supplied HTTP metadata offline, with explicit capture
uncertainty and evidence references. Network assessment tools and rmap integration
remain unimplemented. The older HTTP-review example still points to a future
script that does not exist yet.

## Local MCP server

The server is the first step toward exposing owner-written Python tools to rmap.
It includes the offline HTTP evidence-review tool. DNS operations are not
registered. See [the server guide](docs/mcp-server.md) for the structure,
installation, stdio behavior, offline tests, and official learning resources.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m rmap_tools
```

The process waits for an MCP client on stdin/stdout; a quiet terminal is expected.
No API key or running model is needed for the diagnostic tool.

## Intended workflow

1. Learn MCP discovery and calls using the server_info diagnostic tool.
2. Manually verify `http_header_review` with synthetic evidence and inspect its
   typed results before adding further assessment logic.
3. Register reviewed tools explicitly; the old manifests are still design examples,
   not a working MCP allowlist or dynamic plugin loader.
4. Connect rmap's future MCP client, preserving Rust authorization, budgets,
   deadlines, evidence recording, and model feedback.
5. Expand OSINT/assessment tools incrementally. Retain focused checks per change;
   broader lab validation follows the assembled workflow. Multi-model support and
   then multi-agent execution come last.

Use a locally installed, pinned Git revision rather than fetching or updating
scripts in response to a model request. Manual and model-requested tool execution
must share the future Rust validation and recording path.

The model should select registered tool identifiers and arguments, never arbitrary
shell commands or script paths. A manifest describes intended behavior; it is not
a sandbox. Trusted Python code can still make other network or filesystem calls.
Stronger enforcement would require process/network isolation.

## Offline HTTP evidence review

`http_header_review` reviews supplied HTTP metadata without network requests,
returns observations separately from review suggestions, and preserves uncertainty
when only selected or truncated headers were retained. See the
[HTTP review guide](docs/http-header-review.md) and its
[synthetic MCP arguments](examples/http-header-review/arguments.json).

The older `http-header-review` manifest remains disabled and refers to a separate,
absent script entry point. It is not the new MCP interface. A header or service
version alone does not establish a vulnerability.

The examples use documentation-only addresses and synthetic evidence. They are
not live assessment findings and cannot currently be executed by rmap.

## Layout

```text
AGENTS.md
pyproject.toml
src/rmap_tools/__init__.py
src/rmap_tools/__main__.py
src/rmap_tools/server.py
src/rmap_tools/diagnostics.py
src/rmap_tools/http_header_review.py
src/rmap_tools/http_review_models.py
tests/test_diagnostics.py
tests/test_server.py
tests/test_http_header_review.py
docs/http-header-review.md
examples/http-header-review/arguments.json
examples/http-header-review/result.json
docs/mcp-server.md
docs/tool-interface.md
examples/tool-manifest.example.json
examples/request.example.json
examples/result.example.json
```

Read the [draft tool interface](docs/tool-interface.md) before implementing a
script. Input/output validation and integration tests should be added alongside
the first real implementation.

To inspect a reproducible local revision after cloning:

```bash
git rev-parse HEAD
```

Record that full commit SHA with any future assessment. Pin it in rmap's future
tool configuration; that configuration and installation mechanism do not exist yet.

See the [0.1.0 release notes](docs/releases/0.1.0.md) for scope and validation.
