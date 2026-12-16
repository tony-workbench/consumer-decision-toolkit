"""Linked cases, the three drills and the validator (plan p.8, p.9)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from decisionkit import cases, drills, validate

ROOT = Path(__file__).resolve().parent.parent


class LinkedCases(unittest.TestCase):
    def test_case_a_five_handoffs(self):
        out = cases.case_a()
        steps = out["steps"]
        self.assertEqual([s["step"] for s in steps], ["01", "02", "03", "04", "05"])
        for s in steps:
            self.assertEqual(s["user_can"], ["pause", "add evidence", "leave"])
            self.assertTrue(s["user_decision"])
        self.assertIn("$33.00", steps[0]["app_result"])
        self.assertIn("$29.00", steps[0]["app_result"])
        for s in steps[:4]:
            self.assertTrue(s["handoff"]["user_accepted"])
            self.assertEqual(set(s["handoff"]["fields_passed"]), set(s["handoff"]["fields_proposed"]))
        self.assertIn("removes it: True", steps[1]["app_result"])
        self.assertEqual(steps[2]["third_party_status"], "to_confirm")
        self.assertIn("return_window.start_event", steps[2]["still_missing"])
        self.assertEqual(steps[3]["deadline"]["final_action"], "request")
        self.assertEqual(steps[3]["deadline"]["last_date"], "2026-12-19")   # delivered Dec 4, 15 days from Dec 5
        self.assertTrue(steps[3]["reminder_on"])
        self.assertEqual(steps[4]["final_status"], "matches")
        self.assertEqual(steps[4]["steps"][1]["status"], "possible")        # lot unreadable before the retake
        self.assertTrue(steps[4]["official_information"]["fictional_notice"])

    def test_case_b_contract_on_its_own(self):
        out = cases.case_b()
        self.assertIn("written notice", out["cancellation_quote"])
        self.assertEqual(out["reminder_status"], "scheduled")
        self.assertTrue(out["calendar_file"])
        self.assertTrue(out["contract_version_kept"].endswith("@v1"))
        self.assertEqual(out["notice_proofs"], 1)

    def test_interruption(self):
        out = cases.interruption()
        self.assertEqual(out["during_outage"]["status"], "incomplete")
        self.assertTrue(out["during_outage"]["saved"])
        self.assertEqual(out["reminders_for_order"], 1)
        self.assertEqual(out["recall_todo_after_return_finished"], "today")
        self.assertEqual(out["return_reminders_before_recall_done"], out["return_reminders_after_recall_done"])
        self.assertEqual(out["recall_todo_after_done"], "handled")
        self.assertTrue(out["independent"])


class Drills(unittest.TestCase):
    def test_stale_source(self):
        out = drills.drill_stale_source()
        self.assertTrue(out["passed"], out)
        self.assertTrue(out["history_kept"])
        self.assertTrue(any(a["product"] == "returnby" for a in out["affected"]))

    def test_concurrent_approval(self):
        out = drills.drill_concurrent()
        self.assertEqual((out["charged"], out["refused"]), (1, 1))
        self.assertLessEqual(out["ledger_total_minor"], out["cap_minor"])

    def test_user_exit(self):
        out = drills.drill_user_exit()
        self.assertTrue(out["passed"], out)
        self.assertGreater(out["before"]["originals"], 0)


class Validator(unittest.TestCase):
    def copy(self):
        d = Path(tempfile.mkdtemp(prefix="dk-val-"))
        shutil.copytree(ROOT / "evidence", d / "evidence")
        if (ROOT / "docs").exists():
            shutil.copytree(ROOT / "docs", d / "docs")
        if (ROOT / "README.md").exists():
            shutil.copy(ROOT / "README.md", d / "README.md")
        else:  # the top-level README is written by the lead; a placeholder keeps these tests about one thing each
            (d / "README.md").write_text("# Consumer Decision Toolkit\n")
        return d

    def test_repository_passes(self):
        out = validate.run(self.copy())
        self.assertTrue(out["ok"], json.dumps(out, indent=1)[:2000])
        self.assertGreater(out["claims_checked"], 100)

    def test_changed_demo_number_fails(self):
        d = self.copy()
        f = d / "evidence/haggle/demo.json"
        data = json.loads(f.read_text())
        data["measured"]["total_minor"] = 3200
        f.write_text(json.dumps(data))
        out = validate.run(d)
        self.assertFalse(out["ok"])
        self.assertTrue(any("total_minor" in e for p in out["products"] for e in p["errors"]))

    def test_zero_samples_fail(self):
        d = self.copy()
        f = d / "evidence/recallcheck/eval-200.json"
        data = json.loads(f.read_text())
        data["denominator"] = 0
        f.write_text(json.dumps(data))
        self.assertFalse(validate.run(d)["ok"])

    def test_readme_number_typed_by_hand_fails(self):
        d = self.copy()
        r = d / "README.md"
        text = r.read_text() if r.exists() else ""
        r.write_text(text + "\n| x | 79 of 80 <!-- claim:fineprint#0 value:79 --> |\n")
        out = validate.run(d)
        self.assertFalse(out["ok"])
        self.assertTrue(out["readme_errors"])

    def test_missing_readme_fails(self):
        d = self.copy()
        (d / "README.md").unlink()
        out = validate.run(d)
        self.assertFalse(out["ok"])
        self.assertTrue(any("missing" in e for e in out["readme_errors"]))

    def _first_claim(self, d):
        for product in ("haggle", "fineprint", "policybook", "returnby", "recallcheck"):
            f = d / "evidence" / product / "claims.json"
            if not f.exists():
                continue
            claims = json.loads(f.read_text())
            claims = claims.get("claims", claims) if isinstance(claims, dict) else claims
            for i, c in enumerate(claims):
                v = c.get("value")
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return product, i, v
        self.skipTest("no numeric claim")

    def test_docs_marker_with_changed_number_fails(self):
        d = self.copy()
        product, i, v = self._first_claim(d)
        doc = d / "docs" / product / "zz-marker-test.md"
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(f"Measured: {v} <!-- claim:{product}#{i} value:{v} -->\n")
        good = validate.run(d)
        self.assertEqual(good["docs_errors"], [], good["docs_errors"])
        self.assertGreaterEqual(good["doc_lines_checked"], 1)
        wrong = v + 1
        doc.write_text(f"Measured: {wrong} <!-- claim:{product}#{i} value:{wrong} -->\n")
        bad = validate.run(d)
        self.assertFalse(bad["ok"])
        self.assertTrue(bad["docs_errors"])
        doc.write_text(f"Measured: {wrong} <!-- claim:{product}#{i} value:{v} -->\n")
        self.assertTrue(validate.run(d)["docs_errors"], "the typed number must match the marker")

    def test_batch_file_without_denominator_fails_but_traces_pass(self):
        d = self.copy()
        before = validate.run(d)
        before_errors = sum(len(p["errors"]) for p in before["products"])
        (d / "evidence/haggle/zz-batch.json").write_text(json.dumps({"measured": {"x": 1}, "sample_source": "s", "simulated_model": True}))
        out = validate.run(d)
        haggle = next(p for p in out["products"] if p["product"] == "haggle")
        self.assertTrue(any("zz-batch.json" in e and "denominator" in e for e in haggle["errors"]))
        (d / "evidence/haggle/zz-batch.json").unlink()
        (d / "evidence/haggle/zz-traces.json").write_text(json.dumps([{"step": 1}]))
        after = validate.run(d)
        self.assertEqual(sum(len(p["errors"]) for p in after["products"]), before_errors)


if __name__ == "__main__":
    unittest.main()
