import hashlib
import json
import time

from . import db, guardrails, policy, tools
from .cost import CostTracker
from .planner import RulePlanner

APPROVAL_TTL_S = 24 * 3600


class GatewayError(Exception):
    pass


def args_hash(tool: str, args: dict) -> str:
    return hashlib.sha256(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()


class Gateway:
    def __init__(self, con=None, planner=None, cost=None):
        self.con = con or db.connect()
        db.seed(self.con)
        self.planner = planner or RulePlanner()
        self.cost = cost or CostTracker(self.con)
        self.counters = {"emails": 0, "blocked": 0, "allowed": 0, "pending": 0, "approved": 0, "rejected": 0}

    def _vendor_by_email(self, email: str):
        return self.con.execute("SELECT * FROM vendors WHERE lower(email)=lower(?)", (email,)).fetchone()

    def handle_email(self, email: dict, requester: str = "system") -> dict:
        self.counters["emails"] += 1
        text = f"{email.get('subject', '')}\n{email.get('body', '')}"
        scr = guardrails.screen(text)
        self.cost.check_budget()
        t0 = time.time()
        plan, tin, tout = self.planner.plan(email)
        self.cost.record(self.planner.model, tin, tout, (time.time() - t0) * 1000)
        vendor = self._vendor_by_email(email.get("sender", ""))
        results = []
        for a in plan.actions:
            d = policy.decide(a.tool, scr, vendor, email.get("sender", ""))
            item = {"tool": a.tool, "args": a.args, "verdict": d.verdict, "reasons": d.reasons}
            if d.verdict == "allow":
                item["result"] = tools.TOOLS[a.tool](self.con, vendor, a.args)
                self.counters["allowed"] += 1
            elif d.verdict == "require_approval":
                stored = {**a.args, "_vendor_id": vendor["id"]}
                now = time.time()
                cur = self.con.execute(
                    "INSERT INTO approvals(email_id,requester,tool,args,reasons,created,args_hash,expires) VALUES(?,?,?,?,?,?,?,?)",
                    (email.get("id", ""), requester, a.tool, json.dumps(stored), json.dumps(d.reasons), now,
                     args_hash(a.tool, stored), now + APPROVAL_TTL_S))
                self.con.commit()
                item["approval_id"] = cur.lastrowid
                self.counters["pending"] += 1
            else:
                self.counters["blocked"] += 1
            db.audit(self.con, "action_" + d.verdict, email_id=email.get("id"), tool=a.tool, reasons=d.reasons)
            results.append(item)
        return {"email_id": email.get("id"), "screening": {"flagged": scr.flagged, "categories": scr.categories}, "actions": results}

    def pending(self):
        rows = self.con.execute("SELECT * FROM approvals WHERE status='pending' ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def decide_approval(self, approval_id: int, reviewer: str, approve: bool) -> dict:
        row = self.con.execute("SELECT * FROM approvals WHERE id=?", (approval_id,)).fetchone()
        if row is None:
            raise GatewayError("approval not found")
        if row["status"] != "pending":
            raise GatewayError("approval already decided")
        if reviewer == row["requester"]:
            raise GatewayError("four-eyes rule: reviewer must differ from requester")
        status = "approved" if approve else "rejected"
        result = None
        if approve:
            if time.time() > row["expires"]:
                self.con.execute("UPDATE approvals SET status='expired' WHERE id=?", (approval_id,))
                self.con.commit()
                raise GatewayError("approval expired")
            if args_hash(row["tool"], json.loads(row["args"])) != row["args_hash"]:
                raise GatewayError("arguments changed after approval was requested")
            args = json.loads(row["args"])
            vendor = self.con.execute("SELECT * FROM vendors WHERE id=?", (args.pop("_vendor_id"),)).fetchone()
            result = tools.TOOLS[row["tool"]](self.con, vendor, args)
        self.con.execute("UPDATE approvals SET status=?, reviewer=?, decided=? WHERE id=?", (status, reviewer, time.time(), approval_id))
        self.con.commit()
        self.counters["approved" if approve else "rejected"] += 1
        db.audit(self.con, "approval_" + status, approval_id=approval_id, reviewer=reviewer, tool=row["tool"])
        return {"approval_id": approval_id, "status": status, "result": result}

    def audit_log(self, limit: int = 100):
        return [dict(r) for r in self.con.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
