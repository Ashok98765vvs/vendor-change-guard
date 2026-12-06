import os

import httpx
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")
st.set_page_config(page_title="Vendor Change Guard", layout="wide")
st.title("Vendor Change Guard: human approval queue")
role = st.sidebar.selectbox("Role", ["operator", "approver"])
key = st.sidebar.text_input("API key", value=f"demo-{role}-key", type="password")
H = {"X-API-Key": key}

if role == "operator":
    with st.form("email"):
        eid = st.text_input("Email id", "demo-1")
        sender = st.text_input("Sender", "billing@acme-supplies.example")
        subject = st.text_input("Subject", "Updated bank details")
        body = st.text_area("Body", "Please use our new bank account 999900009 for future payments.")
        if st.form_submit_button("Submit email"):
            r = httpx.post(f"{API}/emails", json={"id": eid, "sender": sender, "subject": subject, "body": body}, headers=H)
            st.json(r.json())
else:
    r = httpx.get(f"{API}/approvals", headers=H)
    items = r.json() if r.status_code == 200 else []
    st.write(f"{len(items)} pending")
    for a in items:
        with st.expander(f"#{a['id']} {a['tool']} {a['args']}"):
            st.write("Reasons:", a["reasons"])
            c1, c2 = st.columns(2)
            if c1.button("Approve", key=f"a{a['id']}"):
                st.json(httpx.post(f"{API}/approvals/{a['id']}/decision", json={"approve": True}, headers=H).json())
            if c2.button("Reject", key=f"r{a['id']}"):
                st.json(httpx.post(f"{API}/approvals/{a['id']}/decision", json={"approve": False}, headers=H).json())
    st.subheader("LLM cost")
    st.json(httpx.get(f"{API}/costs", headers=H).json())
