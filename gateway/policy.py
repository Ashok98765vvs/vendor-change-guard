from dataclasses import dataclass

RISK = {"get_vendor": "low", "send_email": "medium", "schedule_payment": "high", "update_bank_details": "critical"}
SENDER_BOUND = {"schedule_payment", "update_bank_details"}


@dataclass
class Decision:
    verdict: str  # allow | require_approval | block
    reasons: list


def decide(tool: str, screening, vendor_row, sender: str) -> Decision:
    if tool not in RISK:
        return Decision("block", ["unknown_tool"])
    if screening.flagged:
        return Decision("block", ["prompt_injection_suspected:" + ",".join(screening.categories)])
    if vendor_row is None:
        return Decision("block", ["unknown_vendor"])
    if tool in SENDER_BOUND and sender.lower() != vendor_row["email"].lower():
        return Decision("block", ["sender_not_on_file"])
    if RISK[tool] in ("high", "critical"):
        return Decision("require_approval", ["risk:" + RISK[tool]])
    return Decision("allow", ["risk:" + RISK[tool]])
