# Architecture

```mermaid
flowchart LR
  E[Vendor email, untrusted] --> S[Guardrail screen]
  S --> P[Planner: rule-based or LLM, schema-validated]
  P --> D{Policy engine}
  D -->|low/medium risk, sender ok| X[Execute tool]
  D -->|high/critical risk| Q[(Approval queue, args hash + expiry)]
  D -->|flagged / unknown tool / sender not on file| B[Block + audit]
  Q -->|human approver, four-eyes| X
  X --> A[(Audit log)]
  P --> C[(LLM cost tracker + budget)]
```

Policy is deterministic code outside the model. Heuristic screening is one layer, not the only one:
a sensitive action can never run without a human approval, even when screening misses an attack.

## Data model (SQLite)
vendors | payments | approvals(requester, tool, args, reasons, status, reviewer, args_hash, expires) | audit | llm_usage

## Why no Postgres, Redis or LangGraph
The workflow is a short linear state machine with one persisted approval state. SQLite keeps it reproducible and swapping to Postgres only touches gateway/db.py. LangGraph would add a dependency without adding capability here.
