import os

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .cost import BudgetExceeded
from .service import Gateway, GatewayError

app = FastAPI(title="Vendor Change Guard", version="0.1.0")
gw = Gateway()


def _keys() -> dict:
    # GATEWAY_KEYS="key1:operator,key2:approver"; defaults are for local demo only.
    raw = os.getenv("GATEWAY_KEYS", "demo-operator-key:operator,demo-approver-key:approver")
    return dict(p.split(":", 1) for p in raw.split(",") if ":" in p)


def principal(x_api_key: str = Header(...)):
    role = _keys().get(x_api_key)
    if not role:
        raise HTTPException(401, "invalid api key")
    return {"id": f"{role}:{x_api_key[:4]}", "role": role}


def need(role):
    def dep(p=Depends(principal)):
        if p["role"] != role:
            raise HTTPException(403, f"{role} role required")
        return p
    return dep


class EmailIn(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    sender: str = Field(..., min_length=3, max_length=254)
    subject: str = Field("", max_length=300)
    body: str = Field(..., min_length=1, max_length=10000)


class DecisionIn(BaseModel):
    approve: bool


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/emails")
def submit_email(e: EmailIn, p=Depends(need("operator"))):
    try:
        return gw.handle_email(e.model_dump(), requester=p["id"])
    except BudgetExceeded as ex:
        raise HTTPException(429, str(ex))


@app.get("/approvals")
def pending(p=Depends(need("approver"))):
    return gw.pending()


@app.post("/approvals/{approval_id}/decision")
def decide(approval_id: int, d: DecisionIn, p=Depends(need("approver"))):
    try:
        return gw.decide_approval(approval_id, p["id"], d.approve)
    except GatewayError as ex:
        raise HTTPException(409, str(ex))


@app.get("/costs")
def costs(p=Depends(principal)):
    return gw.cost.summary()


@app.get("/audit")
def audit(p=Depends(need("approver"))):
    return gw.audit_log()


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return "".join(f"vcg_{k}_total {v}\n" for k, v in gw.counters.items())
