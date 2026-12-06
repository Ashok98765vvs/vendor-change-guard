# Security
- Email text is untrusted data. Screening flags known injection phrasing, zero-width obfuscation and encoded blobs.
- Screening is heuristic and measurably incomplete (see README). The control that matters is policy: high and critical actions always need a human.
- Payments and bank changes are bound to the sender address on file; unknown tools are blocked.
- Approvals are single-use, expire after 24h, are bound to a hash of the arguments, and enforce four-eyes (reviewer differs from requester).
- The optional OpenAI planner delimits untrusted text, validates JSON against a schema, and cannot use tools outside the allowlist.
- Secrets: only `.env.example` is committed. Demo API keys in code are for local use only; set `GATEWAY_KEYS` in any real deployment.
- Known gaps: no TLS termination, no rate limiting, SQLite is single-node, reviewer identity is an API key (no SSO), and a compromised vendor mailbox still reaches the human queue.
