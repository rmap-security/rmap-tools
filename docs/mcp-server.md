# Local MCP server scaffold

This package provides one local stdio MCP server with two registered tools:
`server_info` returns the package's name/version; `http_header_review` reviews
supplied HTTP metadata offline. Neither performs network lookup, target probing,
file reading, or AI requests. See [HTTP review](http-header-review.md) for its
strict models, capture semantics, synthetic example, and limitations.
DNS operations are not implemented or registered in this release.
rmap does not connect to this server yet.

## Structure and responsibilities

```text
pyproject.toml                    package metadata, SDK dependency, shell command
src/rmap_tools/__init__.py        shared server name and package version
src/rmap_tools/__main__.py        python -m rmap_tools entry point
src/rmap_tools/server.py          explicit registration and stdio transport
src/rmap_tools/diagnostics.py     typed diagnostic result and handler
src/rmap_tools/http_review_models.py strict HTTP review inputs/results
src/rmap_tools/http_header_review.py offline review and uncertainty handling
tests/test_diagnostics.py         dependency-free stream/serialization check
tests/test_server.py              in-memory SDK discovery/call tests
```

`create_server()` builds a server object; it does not start the transport.
`server.tool()(server_info)` explicitly registers that handler, using its name,
docstring, parameters, and return annotation to describe the tool. `ServerInfo`
is a dataclass defining the structured output. `main()` starts stdio; the
`__main__` module and installed console command call that same entry point.

There is no dynamic script discovery, command execution tool, HTTP listener,
model connection, or assessment framework. Later tool logic belongs in separate
modules; registering a tool must be an explicit change.

## Install and launch

From the repository root, using Python 3.11 or newer:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m rmap_tools
```

Alternatively, run `.venv/bin/rmap-tools-mcp` after installation.
Installation downloads dependencies when they are not cached. The MCP SDK is
pinned to 2.3.0; this is not a full transitive-dependency lockfile.

Running the server alone may appear to do nothing: it waits for MCP messages
from a client. Do not add a banner or ordinary `print()` to stdout. MCP owns
stdout; diagnostics belong on stderr. This is a persistent MCP exchange, not
the older draft's one-JSON-object-at-EOF script protocol.

## Validate without a target or model

After installing the package:

```bash
.venv/bin/python -B -m unittest discover -s tests -v
```

The SDK tests use `Client(create_server(), raise_exceptions=True)` in memory.
They check that exactly the two approved tools are advertised, that diagnostic
and HTTP review calls return structured results, invalid input is rejected, and
the unregistered DNS tool is rejected. No server
port is opened and no provider or target is contacted. These tests do not
establish real subprocess/stdio interoperability or rmap integration.

For inspection with a separate client, from the repository root:

```bash
npx @modelcontextprotocol/inspector .venv/bin/python -m rmap_tools
```

The Inspector may download its own dependencies. In its Tools view, list tools
and call `server_info` with empty arguments `{}`. Expect `name` and `version`,
not scan results or a health/security verdict. Inspector execution is a manual
next step, not a claim that it was performed while preparing this scaffold.

## First learning steps

1. Read the handler's return type and identify the fields it promises.
2. Find where the handler is registered and where stdio starts.
3. Use discovery to inspect the generated input/output schemas.
4. Call the diagnostic tool and distinguish structured data from display text.
5. Inspect the HTTP evidence-review tool's input model and capture semantics
   before designing additional assessment rules.

Keep observations, hypotheses, and limitations separate. A later MCP client in
Rust must approve registered tools, validate scope and arguments, reserve shared
limits, and record results. MCP is not a process or network sandbox.

## Official reading

- [Python SDK first steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/)
- [Python server execution](https://py.sdk.modelcontextprotocol.io/run/)
- [Structured output](https://py.sdk.modelcontextprotocol.io/servers/structured-output/)
- [In-memory tests](https://py.sdk.modelcontextprotocol.io/get-started/testing/)
- [MCP tools](https://modelcontextprotocol.io/specification/latest/server/tools)
- [MCP stdio](https://modelcontextprotocol.io/specification/latest/basic/transports/stdio)

This scaffold uses the official Python SDK v2 API (`MCPServer`), not the older
v1 `FastMCP` import or the separate FastMCP package. Check supported protocol
revisions before implementing the Rust client. Do not combine examples from
different SDK major versions.
