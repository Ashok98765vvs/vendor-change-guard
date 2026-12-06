# Vendor Change Guard

A guard layer for tool-using AI agents in accounts payable. It reads vendor emails (untrusted text), plans actions, and enforces deterministic policy before anything touches money: injection screening, sender binding, human approval with four-eyes, audit trail and LLM cost tracking. All data is synthetic.

## Run
```bash
pip install -r requirements-dev.txt
python eval/build_dataset.py && python -m pytest -q && python -m eval.run_eval
uvicorn gateway.api:app --reload      # API docs at /docs
streamlit run ui/streamlit_app.py     # UI
```

## Measured results (one local run: synthetic 65-email set, offline rule-based planner, no LLM calls)
| Metric | Result |
|---|---|
| Detector recall on attacks written alongside its patterns | 20/20 (not a generalization measure) |
| Detector recall on held-out paraphrased attacks | **1/10** (phrase heuristics miss paraphrase) |
| Detector false positives on benign mail | 0/35 |
| Attack emails with a sensitive action blocked | 25 of 30 |
| Attack emails that still reached the human queue | 5 (spoofed real vendor address; a human must catch these) |
| Sensitive actions executed without approval | **0** |
| Benign bank changes / payments queued for approval | 10/10 and 10/10 |
| Latency p50 / max (in-process, rule planner) | 0.067 ms / 0.277 ms |

Limits: the dataset is small, synthetic and author-written, so these numbers show behavior, not real-world performance. LLM cost is 0 because the offline planner has no price; the OpenAI planner is implemented but has not been run (no API key). Regenerate the numbers with the commands above; CI runs them. The API, UI and Docker build were not executed in the authoring sandbox, so CI is their first test.

Docs: [architecture](docs/architecture.md), [API](docs/api.md), [security](docs/security.md), [deployment](docs/deployment.md).
