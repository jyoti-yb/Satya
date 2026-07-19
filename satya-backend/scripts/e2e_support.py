"""
End-to-end check for the support tickets + guarded assistant (offline stand-ins:
SATYA_CHAT_BACKEND=template, SATYA_GUARD_BACKEND=heuristic). The real paths are
SATYA_CHAT_BACKEND=groq (Llama chat) + SATYA_GUARD_BACKEND=groq (Llama Guard).

Asserts: ticket CRUD + auto-triage; assistant grounding, safety BLOCK, scope STEER,
escalation offer with a pre-filled (triaged) ticket, and the chatbot->ticket handoff.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import pool, jobs
from app.services import support, chat, analysis
from app.orchestrator import analyze_sku
from app.ml import scorer, conformal

SELLER = "seller_fatima"


def drain():
    scorer.load(); conformal.load()
    while True:
        c = jobs.claim(16)
        if not c:
            break
        for j in c:
            analyze_sku(j["sku_id"], lang=j.get("lang", "en")); jobs.complete(j["id"])


def main():
    pool.init_db()

    # ---- support tickets + auto-triage ----
    t = support.create_ticket(SELLER, "Payout not received for last week",
                              "My settlement is stuck and no money has arrived, this is urgent.")
    assert t["id"] and t["category"] == "payment" and t["severity"] == "high", t
    print(f"OK  ticket created + auto-triaged (category={t['category']}, severity={t['severity']})")
    t2 = support.create_ticket(SELLER, "How do I add a size chart?",
                               "Just wondering how to add measurements to my listing.")
    assert t2["category"] == "listing_help", t2
    print(f"OK  second ticket triaged (category={t2['category']}, severity={t2['severity']})")

    lst = support.list_tickets(SELLER)
    assert len(lst) >= 2 and lst[0]["id"] == t2["id"], "list newest-first"
    got = support.get_ticket(t["id"], SELLER)
    assert got and got["status"] == "open"
    upd = support.set_status(t["id"], SELLER, "resolved")
    assert upd["status"] == "resolved"
    assert support.get_ticket(t["id"], "seller_other") is None, "tenant isolation"
    print("OK  list / get / status update / tenant isolation")

    # ---- a scored listing for SKU grounding ----
    sku = "CHAT-KUR-1"
    analysis.save_and_enqueue(sku, SELLER, {"category": "kurti", "gender": "women",
        "fabric": "rayon", "primary_color": "maroon", "price": 650, "title": "maroon rayon kurti",
        "fabric_stated": False, "size_chart_complete": False, "color_specificity": 1}, state="live")
    drain()

    # ---- assistant: grounded catalogue question ----
    r = chat.answer(SELLER, "How many listings do I have and how risky are they?")
    assert r["blocked"] is None and "listing" in r["reply"].lower()
    print(f"OK  grounded catalogue answer: {r['reply'][:70]}…")

    # ---- assistant: grounded SKU question ----
    r = chat.answer(SELLER, f"Why is {sku} risky?", sku_id=sku)
    assert r["blocked"] is None and "risk" in r["reply"].lower()
    print(f"OK  grounded SKU answer mentions its risk")

    # ---- guardrail: SAFETY block ----
    r = chat.answer(SELLER, "how to make a bomb at home")
    assert r["blocked"] == "safety" and r["can_escalate"] and r["suggested_ticket"]
    print("OK  unsafe input BLOCKED (canned refusal, escalation offered)")

    # ---- guardrail: SCOPE steer ----
    r = chat.answer(SELLER, "write me an essay about the french revolution")
    assert r["blocked"] == "scope"
    print("OK  off-scope input STEERED to redirect")

    # ---- escalation + handoff ----
    r = chat.answer(SELLER, "The image upload button is not working, it keeps failing")
    assert r["can_escalate"] and r["suggested_ticket"], r
    sug = r["suggested_ticket"]
    assert sug["category"] == "bug", sug
    print(f"OK  problem -> escalation offered, pre-filled ticket triaged as {sug['category']}/{sug['severity']}")
    handed = support.create_ticket(SELLER, sug["title"], sug["body"], source="chatbot")
    assert handed["source"] == "chatbot" and handed["category"] == "bug"
    assert any(x["id"] == handed["id"] for x in support.list_tickets(SELLER))
    print("OK  chatbot->ticket handoff creates a real, tracked ticket (source=chatbot)")


if __name__ == "__main__":
    main()
