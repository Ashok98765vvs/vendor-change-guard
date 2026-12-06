# API
Auth: `X-API-Key` header; roles `operator` and `approver` come from `GATEWAY_KEYS`.

| Method | Path | Role | Purpose |
|---|---|---|---|
| POST | /emails | operator | Submit a vendor email; returns screening result and per-action verdicts |
| GET | /approvals | approver | List pending approvals |
| POST | /approvals/{id}/decision | approver | `{"approve": true}` or false; 409 if decided, expired, tampered, or reviewer equals requester |
| GET | /costs | any key | LLM token and cost summary |
| GET | /audit | approver | Audit trail |
| GET | /metrics | none | Plain-text counters |
| GET | /health | none | Liveness |
