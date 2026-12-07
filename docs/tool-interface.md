# Draft tool interface

This is a proposed interface for future scripts and rmap's future runner. It is
not an implemented protocol, installed plugin system, or MCP server. The examples
are disabled documentation fixtures; their proposed script entrypoint is absent.
The contract may change when the first tool and Rust adapter are implemented.

## Manifest

`examples/tool-manifest.example.json` describes one registered tool. Its ID is
independent of a filesystem path. A future runner should resolve the entrypoint
inside an owner-reviewed local checkout and record the full repository commit SHA
and tool version. It must not clone/update a repository on a model's instruction.

The manifest declares an interpreter, entrypoint, input/output JSON Schemas,
capabilities, and proposed limits. `enabled: false` makes this example explicitly
non-runnable. No current component loads or enforces the manifest.

Network/state-change flags describe the tool's intended effects. They do not
prevent arbitrary Python code from doing something else. Manifest validation is
not network isolation or an authorization decision.

## Input and output

- Read one UTF-8 JSON object from stdin, ending at EOF. Do not use prompts or input
  from an interactive terminal. Arguments live in the `arguments` object.
- Write exactly one UTF-8 JSON object followed by a newline to stdout. Do not mix
  progress messages, banners, or Python representations with the JSON result.
- Write concise diagnostics to stderr. Do not log secrets or raw sensitive inputs.
- Return observations separately from hypotheses and limitations. Identify the
  request/tool version so the runner can reject mismatched or malformed replies.
- Successful execution exits 0; a finding is not itself an execution failure.
  A tool unable to complete should return an explanatory error and exit nonzero.
  The runner must handle failures with missing/invalid JSON or partial output.

The request example supplies synthetic captured HTTP metadata; the response example
illustrates an observation with no claimed vulnerability. rmap currently has no
lossless JSON assessment export, so these files are not current rmap output and
cannot simply be piped from its Markdown report.

## Runner responsibilities

The future Rust runner should validate the registered ID and input shape before
execution, check user-approved scope and tool capabilities, and use an explicit
interpreter/argument list rather than shell interpolation. Manual calls and
model-selected calls should follow the same path.

Enforce a deadline, termination/cleanup behavior, bounded stdout/stderr capture,
and output validation. Keep provider credentials out of the child environment
unless a future explicitly authorized tool requires a narrowly supplied credential.
Record the run/request ID, pinned repository SHA, tool version, effective settings,
timestamps/duration, exit status, validated output, and execution errors without
changing the original scan observations.

The example's limits are proposed values, not enforced guarantees. Add offline
tests for validation, timeouts, malformed/oversized output, nonzero exits, and
preservation of evidence when the runner is implemented.

## MCP later

An MCP adapter could publish the same registered tools for other clients. It
should reuse the same runner, input/output validation, scope, and evidence rules.
Do not treat MCP as permission to execute a script or as an execution sandbox.
