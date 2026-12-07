# rmap-tools

Owner-written Python tools for defensive network assessment, intended to extend
[rmap](https://github.com/frankye961/rmap) without replacing its Rust scanner or
moving orchestration into a Python service.

This repository currently contains documentation and interface examples only.
No assessment scripts, runner, package installation, MCP server, or rmap plugin
integration are implemented. The example manifest is disabled and points to a
future script that does not exist yet.

## Intended workflow

1. Write one small Python tool that accepts structured evidence or an explicitly
   scoped target, performs one defined operation, and returns structured results.
2. Register its identifier, input/output shapes, capabilities, and limits in a
   manifest reviewed by the owner.
3. Use a locally installed, pinned Git revision rather than fetching or updating
   scripts in response to a model request.
4. Route both manual and model-selected calls through the same future Rust runner:
   validate inputs, enforce execution limits, record evidence, then present results.
5. Add an MCP adapter later if other clients need tool discovery and invocation.

The model should select registered tool identifiers and arguments, never arbitrary
shell commands or script paths. A manifest describes intended behavior; it is not
a sandbox. Trusted Python code can still make other network or filesystem calls.
Stronger enforcement would require process/network isolation.

## First planned tool

Start with `http-header-review`, which reviews HTTP response metadata already
collected by rmap. It should make no network requests and preserve the distinction
between observed headers, hypotheses, and limitations. A header or service version
alone does not establish a vulnerability.

The examples use documentation-only addresses and synthetic evidence. They are
not live assessment findings and cannot currently be executed by rmap.

## Layout

```text
AGENTS.md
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
