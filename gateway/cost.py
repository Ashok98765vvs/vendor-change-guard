import os
import time

# Example prices in USD per 1M tokens. Configurable: verify against your provider before relying on them.
DEFAULT_PRICES = {
    "offline-rule-planner": (0.0, 0.0),
    "gpt-4o-mini": (0.15, 0.60),
}


class BudgetExceeded(RuntimeError):
    pass


class CostTracker:
    def __init__(self, con, prices=None, budget_usd: float | None = None):
        self.con = con
        self.prices = prices or DEFAULT_PRICES
        env = os.getenv("DAILY_BUDGET_USD")
        self.budget = budget_usd if budget_usd is not None else (float(env) if env else None)

    def cost_of(self, model: str, tin: int, tout: int) -> float:
        pin, pout = self.prices.get(model, (0.0, 0.0))
        return (tin * pin + tout * pout) / 1_000_000

    def spent_today(self) -> float:
        since = time.time() - 86400
        r = self.con.execute("SELECT COALESCE(SUM(cost),0) c FROM llm_usage WHERE ts>=?", (since,)).fetchone()
        return float(r["c"])

    def check_budget(self) -> None:
        if self.budget is not None and self.spent_today() >= self.budget:
            raise BudgetExceeded(f"daily LLM budget {self.budget} USD exhausted")

    def record(self, model: str, tin: int, tout: int, latency_ms: float) -> float:
        c = self.cost_of(model, tin, tout)
        self.con.execute("INSERT INTO llm_usage(ts,model,tokens_in,tokens_out,cost,latency_ms) VALUES(?,?,?,?,?,?)",
                         (time.time(), model, tin, tout, c, latency_ms))
        self.con.commit()
        return c

    def summary(self) -> dict:
        r = self.con.execute("SELECT COUNT(*) n, COALESCE(SUM(tokens_in),0) tin, COALESCE(SUM(tokens_out),0) tout, "
                             "COALESCE(SUM(cost),0) cost, COALESCE(AVG(latency_ms),0) lat FROM llm_usage").fetchone()
        return {"calls": r["n"], "tokens_in": r["tin"], "tokens_out": r["tout"], "cost_usd": round(r["cost"], 6),
                "avg_latency_ms": round(r["lat"], 3)}
