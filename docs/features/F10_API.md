# F10 — REST API

See `docs/API.md` for the contract.

**Design:** stateless FastAPI app. Audit, repair and export run in a separate process that is killed
at the time budget or when the client disconnects. Results stream cell by cell. Request bodies are
capped; nothing is written to disk; no request content is logged; validation errors do not echo
input; a content security policy allows only same-origin resources.

**Acceptance:** upload → validate → audit → repair → re-audit → four exports → re-verify over HTTP;
bad, oversized, infeasible, expired-budget and cancelled requests behave safely.
