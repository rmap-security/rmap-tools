# Offline HTTP header review

`http_header_review` is an explicitly registered MCP tool. It reviews supplied
HTTP response evidence and returns structured observations, defensive review
suggestions, and limitations. It performs no network, file, subprocess, model,
or CVE requests. rmap's Rust client is not connected yet. DNS operations are unavailable.

## Modules

- `src/rmap_tools/http_review_models.py`: strict input/output models and bounds.
- `src/rmap_tools/http_header_review.py`: pure review rules and evidence references.
- `src/rmap_tools/server.py`: explicit registration alongside `server_info`.
- `tests/test_http_header_review.py`: synthetic capture/validation fixtures.
- `tests/test_server.py`: in-memory discovery, calls, and rejection checks.

Pydantic is already required by the MCP SDK; it is now declared directly because
these models import it. No new HTTP client or assessment framework is introduced.

## Call the tool

Restart the MCP server through Inspector after applying the update:

```bash
npx @modelcontextprotocol/inspector .venv/bin/python -m rmap_tools
```

List tools, choose `http_header_review`, and supply the arguments from
[`arguments.json`](../examples/http-header-review/arguments.json):

```json
{
  "response": {
    "evidence_id": "synthetic-http-001",
    "status": 200,
    "is_https": true,
    "collection": "selected",
    "headers_truncated": false,
    "headers": [
      {"name": "Server", "value": "ExampleHTTP/1.0", "truncated": false},
      {"name": "X-Content-Type-Options", "value": "nosniff", "truncated": false}
    ]
  }
}
```

This example is synthetic. The expected structured output is checked into
[`result.json`](../examples/http-header-review/result.json); it is not a live
finding. The `response` object is an MCP argument, not the older manifest request
envelope. The old manifest and script protocol remain disabled design examples.

## Input and capture semantics

Required fields are `evidence_id`, integer `status` (100-599), boolean `is_https`,
and `headers`. Header names are matched case-insensitively without modifying
their stored spelling or values. Duplicate entries stay separate. Output
`header_indices` are zero-based references into the input list, associated with
the top-level evidence ID. Header values are not copied into review text.

`collection` defaults to `selected`. Use `complete` only when the collector
retained every response header without filtering or truncation. Per-header
`truncated` flags and aggregate `headers_truncated` override a completeness
declaration conservatively. `capture_complete` is derived from these declarations;
the tool cannot verify how collection actually happened.

The current Rust collector selects bounded headers. Its `headers_truncated=false`
does not mean all response headers were collected. A future adapter must set
`collection=selected`, preserve truncation flags, and explicitly decode/map the
Rust byte evidence. It must not infer completeness from that flag alone.

| State | Meaning |
| --- | --- |
| `present` | At least one complete occurrence was supplied |
| `present_truncated` | A supplied occurrence was shortened; its value is not interpreted |
| `absent` | No occurrence in a declared complete, untruncated response record |
| `unknown` | No occurrence in a selected or truncated capture |
| `not_applicable` | No HSTS occurrence in the supplied plain-HTTP response; HTTPS host policy remains untested |

Unknown fields and type coercion are rejected. Limits: 32 header entries,
256 ASCII token characters per name, 4096 UTF-8 bytes per value, 16384 total
header bytes including name/value separators, and 128 characters per evidence ID.
Control characters are rejected in values except horizontal tab. Invalid input
is rejected, not silently truncated or treated as a completed review.

## Rules and limits of interpretation

The initial review checks Server, X-Powered-By, Content-Security-Policy,
X-Content-Type-Options, and Strict-Transport-Security.

- Disclosure headers produce an identity-verification/hardening review point,
  not a product identification or CVE match.
- Unobserved browser-policy headers produce a review suggestion only with a
  declared complete capture. Application context and alternative controls remain
  unknown; absence is not a confirmed vulnerability.
- A single, untruncated X-Content-Type-Options value is compared with `nosniff`.
  Repeated or truncated values are not collapsed into an assumed browser policy.
- HSTS supplied over plain HTTP is identified as ignored by browsers. HTTPS
  presence does not establish a valid/effective HSTS policy; domain applicability,
  certificate trust, max-age, and browser behavior are not tested.
- CSP syntax, application rendering, authentication, cookies, CORS, exploitability,
  risk percentages, and site-wide security are outside this first tool.

Results describe supplied data, not an independent observation of a server.
Header values are untrusted evidence. These review results are deterministic
derived data; original measurements are not changed.

## Validation and next step

After installing the package, run:

```bash
.venv/bin/python -B -m unittest discover -s tests -v
```

Tests cover selected/complete/truncated captures, case-insensitive duplicates,
evidence preservation, input and byte bounds, protocol schemas, strict validation,
and unregistered DNS rejection. No live target or AI provider is used.
Preparing tests is not proof they ran: check the delivery notes for actual results.

Next, call the example through Inspector, inspect its uncertainty and evidence
references, then design the Rust client adapter. No Rust scope gate, shared
external-tool budget, or assessment report integration is implemented here.

## Sources

- [MCP Python tool definitions](https://py.sdk.modelcontextprotocol.io/servers/tools/)
- [OWASP response-header guidance](https://secure-headers-project.owasp.org/response-headers/)
- [MDN X-Content-Type-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Content-Type-Options)
- [MDN HSTS semantics](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security)
