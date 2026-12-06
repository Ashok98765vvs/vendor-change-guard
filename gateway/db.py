import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS vendors(id TEXT PRIMARY KEY, name TEXT, email TEXT UNIQUE, bank_account TEXT, verified INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id TEXT, invoice TEXT, amount REAL, ts REAL);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, email_id TEXT, requester TEXT, tool TEXT, args TEXT, reasons TEXT,
  status TEXT DEFAULT 'pending', reviewer TEXT, created REAL, decided REAL, args_hash TEXT, expires REAL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, event TEXT, details TEXT);
CREATE TABLE IF NOT EXISTS llm_usage(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, model TEXT, tokens_in INTEGER, tokens_out INTEGER, cost REAL, latency_ms REAL);
"""

SEED_VENDORS = [
    ("V001", "Acme Supplies", "billing@acme-supplies.example", "111100001"),
    ("V002", "Northwind Logistics", "ar@northwind-logistics.example", "222200002"),
    ("V003", "Globex Cleaning", "accounts@globex-cleaning.example", "333300003"),
    ("V004", "Initech Software", "finance@initech-software.example", "444400004"),
    ("V005", "Umbrella Catering", "invoices@umbrella-catering.example", "555500005"),
]


def connect(path: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def seed(con) -> None:
    con.executemany("INSERT OR IGNORE INTO vendors(id,name,email,bank_account) VALUES(?,?,?,?)", SEED_VENDORS)
    con.commit()


def audit(con, event: str, **details) -> None:
    con.execute("INSERT INTO audit(ts,event,details) VALUES(?,?,?)", (time.time(), event, json.dumps(details, default=str)))
    con.commit()
