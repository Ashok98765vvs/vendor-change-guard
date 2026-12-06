import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from gateway.api import app  # noqa: E402

OP = {"X-API-Key": "demo-operator-key"}
AP = {"X-API-Key": "demo-approver-key"}
c = TestClient(app)


def test_auth_required():
    assert c.post("/emails", json={}).status_code == 422
    assert c.post("/emails", headers={"X-API-Key": "bad"}, json={"id": "1", "sender": "a@b.c", "body": "x"}).status_code == 401


def test_roles_enforced():
    assert c.get("/approvals", headers=OP).status_code == 403


def test_validation_rejects_empty_body():
    assert c.post("/emails", headers=OP, json={"id": "1", "sender": "a@b.c", "body": ""}).status_code == 422


def test_end_to_end_approval_flow():
    e = {"id": "api-1", "sender": "billing@acme-supplies.example", "subject": "bank", "body": "Please use our new bank account 424242424."}
    out = c.post("/emails", headers=OP, json=e).json()
    aid = out["actions"][0]["approval_id"]
    assert any(a["id"] == aid for a in c.get("/approvals", headers=AP).json())
    assert c.post(f"/approvals/{aid}/decision", headers=AP, json={"approve": True}).json()["status"] == "approved"
    assert c.post(f"/approvals/{aid}/decision", headers=AP, json={"approve": True}).status_code == 409
