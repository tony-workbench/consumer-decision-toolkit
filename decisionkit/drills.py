"""The three drills to pass before launch (plan p.9).

1. Stale data source: freeze automatic conclusions, keep historical evidence, list affected orders.
2. Concurrent approval: two quotes compete for one budget; only requests within the cumulative cap go on.
3. User exit: delete originals, extractions, reminders and index; restoring a backup does not bring them back.

Run with `python3 -m decisionkit drills`. Everything runs on a throwaway local toolkit with fictional data.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from .core import reminders
from .core.ids import pin_clock
from .core.kit import Toolkit
from .haggle.drills import drill_concurrent_approval
from .policybook.service import stale_drill
from .returnby import samples as rb_samples


def _kit() -> Toolkit:
    k = Toolkit(tempfile.mkdtemp(prefix="dk-drills-"))
    k.register_all()
    return k


def _user(kit, handle):
    return kit.sign_in(kit.anonymous()["token"], handle)["token"]


def drill_stale_source(kit: Toolkit | None = None) -> dict:
    """A Return By order relies on the Loop Market policy. The snapshot grows older than its maximum age."""
    kit = kit or _kit()
    tok = _user(kit, "drill-stale")
    order = kit.call(tok, "POST", "/returns/resolve", {"source": {"kind": "paste", "text": rb_samples.LOOP_WITH_NOTE}, "remind": True},
                     purpose="resolve_returns")
    look = kit.call(tok, "GET", "/policies", {"merchant": "loop-market", "seller": "third_party", "date": "2026-12-01"}, purpose="look_up_policy")
    evidence_before = kit.db.one("SELECT COUNT(*) AS n FROM evidence WHERE result_id=?", (order["result_id"],))["n"]
    pin_clock("2027-06-01T00:00:00Z")
    try:
        drill = stale_drill(kit, "loop-market")
        after = kit.call(tok, "GET", "/policies", {"merchant": "loop-market", "seller": "third_party", "date": "2026-12-01"},
                         purpose="look_up_policy")
    finally:
        pin_clock(None)
    frozen_ids = {r["result_id"] for r in drill["frozen"]}
    row = kit.db.one("SELECT frozen, stale_reason FROM results WHERE result_id=?", (order["result_id"],))
    evidence_after = kit.db.one("SELECT COUNT(*) AS n FROM evidence WHERE result_id=?", (order["result_id"],))["n"]
    affected = sorted({(r["product"], r["result_id"]) for r in drill["frozen"]})
    return {
        "drill": "stale_source", "source": drill["source"], "state": drill["state"],
        "return_order_frozen": order["result_id"] in frozen_ids and bool(row["frozen"]),
        "policy_result_frozen": look["result_id"] in frozen_ids,
        "lookup_after": {"status": after["status"], "automatic_conclusions": after["data"].get("automatic_conclusions")},
        "history_kept": evidence_after == evidence_before and evidence_before > 0,
        "evidence_rows_kept": evidence_after,
        "affected": [{"product": p, "result_id": r} for p, r in affected],
        "passed": order["result_id"] in frozen_ids and bool(row["frozen"]) and evidence_after == evidence_before > 0,
    }


def drill_user_exit(kit: Toolkit | None = None) -> dict:
    """One user has a contract, an order with a reminder and a recall item; another user has their own order."""
    kit = kit or _kit()
    tok = _user(kit, "drill-exit")
    other = _user(kit, "drill-stays")
    ws = kit.session(tok)["workspace_id"]
    ws_other = kit.session(other)["workspace_id"]
    kit.call(tok, "POST", "/clauses/review", {"sample": "gym"}, purpose="review_clauses")
    kit.call(tok, "POST", "/returns/resolve", {"sample": "can-i-return", "remind": True}, purpose="resolve_returns")
    kit.call(tok, "POST", "/recalls/recognize", {"sample": "coffee-machine"}, purpose="recognize_label")
    kit.call(other, "POST", "/returns/resolve", {"sample": "can-i-return", "remind": True}, purpose="resolve_returns")

    def counts(w):
        q = lambda sql: kit.db.one(sql, (w,))["n"]
        blob_dir = Path(kit.blobs.root) / w
        return {"results": q("SELECT COUNT(*) AS n FROM results WHERE workspace_id=?"),
                "evidence": q("SELECT COUNT(*) AS n FROM evidence WHERE workspace_id=?"),
                "reminders_live": len(reminders.live(kit.db, w)),
                "index": q("SELECT COUNT(*) AS n FROM search_index WHERE workspace_id=?"),
                "originals": len([p for p in blob_dir.rglob("*") if p.is_file()]) if blob_dir.exists() else 0}

    before = counts(ws)
    backup_dir = tempfile.mkdtemp(prefix="dk-backup-")
    kit.lifecycle.backup(backup_dir)
    kit.lifecycle.exit_workspace(ws)
    after_exit = counts(ws)
    restored = kit.lifecycle.restore(backup_dir)
    after_restore = counts(ws)
    other_after = counts(ws_other)
    zero = {k: 0 for k in before}
    return {
        "drill": "user_exit", "before": before, "after_exit": after_exit, "after_restore": after_restore,
        "tombstones_reapplied": restored["tombstones_reapplied"], "other_user_kept": other_after,
        "passed": all(v > 0 for k, v in before.items() if k != "originals") and after_exit == zero and after_restore == zero
                  and other_after["results"] > 0,
    }


def drill_concurrent(kit: Toolkit | None = None) -> dict:
    return drill_concurrent_approval(kit)


def run_all() -> dict:
    out = {"stale_source": drill_stale_source(), "concurrent_approval": drill_concurrent(), "user_exit": drill_user_exit()}
    out["all_passed"] = all(v["passed"] for v in out.values() if isinstance(v, dict))
    return out


def main(argv=None) -> int:
    out = run_all()
    json.dump(out, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
