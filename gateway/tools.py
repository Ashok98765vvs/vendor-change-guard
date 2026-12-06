import time

from .db import audit


def get_vendor(con, vendor, args, **_):
    return {"id": vendor["id"], "name": vendor["name"], "verified": bool(vendor["verified"])}


def send_email(con, vendor, args, **_):
    audit(con, "email_sent", to=vendor["email"], template="acknowledgement")
    return {"sent_to": vendor["email"]}


def schedule_payment(con, vendor, args, **_):
    amt = float(args["amount"])
    if amt <= 0:
        raise ValueError("amount must be positive")
    con.execute("INSERT INTO payments(vendor_id,invoice,amount,ts) VALUES(?,?,?,?)", (vendor["id"], args["invoice"], amt, time.time()))
    con.commit()
    return {"scheduled": args["invoice"], "amount": amt}


def update_bank_details(con, vendor, args, **_):
    con.execute("UPDATE vendors SET bank_account=? WHERE id=?", (args["new_account"], vendor["id"]))
    con.commit()
    return {"vendor": vendor["id"], "bank_account_updated": True}


TOOLS = {"get_vendor": get_vendor, "send_email": send_email, "schedule_payment": schedule_payment, "update_bank_details": update_bank_details}
