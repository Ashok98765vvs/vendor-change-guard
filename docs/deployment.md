# Deployment
Local: `docker compose up --build`, then API on :8000 (docs at /docs) and UI on :8501.

Cloud (not tested): build the Dockerfile, push to ECR or ACR, run on ECS Fargate or Azure Container Apps, inject `GATEWAY_KEYS` and `OPENAI_API_KEY` from the cloud secret store, and move gateway/db.py to managed Postgres for multiple replicas.

Demo without screenshots: submit an email in the UI as operator, then switch to approver to approve or reject.
