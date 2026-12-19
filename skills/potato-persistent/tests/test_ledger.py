"""Run each command as a new process in a throwaway workspace."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "ledger.py"


class Ledger(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = json.loads((SKILL / "references/example.json").read_text(encoding="utf-8"))
        self.plan["budget"] = 10
        self.tasks = self.plan["tasks"]
        self.report = self.root / ".orchestrator/demo/CODEX_HANDOFF.md"
        self.original = self.root / "CODEX_HANDOFF.md"
        self.original.write_text("unchanged", encoding="utf-8")

    def cli(self, *args, ok=True, run="demo"):
        result = subprocess.run([sys.executable, str(SCRIPT), run, *args], cwd=self.root,
                                input=json.dumps(self.plan), capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def snapshot(self):
        return json.loads(self.cli("show"))

    def accept(self, task):
        self.cli("start", task, "qa")
        self.cli("verify", task)
        (self.root / task).write_text("run-1", encoding="utf-8")
        self.cli("pass", task, task)

    def test_read_only_and_invalid_contract(self):
        self.plan["level"] = "Design"
        self.cli("check", "-")
        self.cli("init", "-", ok=False)
        self.cli("status", ok=False)
        self.tasks["routine"]["depends"] = ["journey"]
        self.cli("check", "-", ok=False)
        self.tasks["routine"]["depends"] = ["unknown"]
        self.cli("check", "-", ok=False)
        self.tasks["routine"]["depends"] = []
        self.tasks["routine"]["writes"] = ["../other"]
        self.cli("check", "-", ok=False)
        self.assertFalse((self.root / ".orchestrator").exists())

    def test_gate_evidence_and_recovery(self):
        self.cli("init", "-")
        self.cli("init", "-", ok=False)
        self.cli("gate", ok=False)
        self.assertEqual(json.loads(self.cli("plan")), self.plan)
        self.cli("start", "journey", "a", ok=False)
        self.cli("start", "routine", "a")
        self.cli("pass", "routine", "CODEX_HANDOFF.md", ok=False)
        self.cli("verify", "routine")
        self.cli("pass", "routine", "missing", ok=False)
        self.assertEqual(self.snapshot()["rows"]["routine"]["state"], "VERIFYING")
        self.cli("block", "routine", "lost agent")
        self.cli("resume", "routine", "checked partial output")
        self.accept("routine")
        self.assertIn("3/7", self.cli("status"))
        self.accept("hearth")
        self.accept("journey")
        self.cli("gate")
        self.assertIn("7/7", self.cli("status"))
        original_report = self.report.read_bytes()
        self.report.unlink()
        self.cli("handoff")
        self.assertEqual(self.report.read_bytes(), original_report)
        self.assertEqual(self.original.read_text(encoding="utf-8"), "unchanged")
        (self.root / "hearth").write_text("run-2", encoding="utf-8")
        self.cli("gate", ok=False)
        self.cli("audit")
        r = self.snapshot()["rows"]
        self.assertEqual({k: v["state"] for k, v in r.items()},
                         {"routine": "PASSED", "hearth": "STALE", "journey": "STALE"})
        self.cli("resume", "journey", "queued")
        self.assertEqual(self.snapshot()["rows"]["journey"]["state"], "PENDING")

    def test_ownership_capacity_and_stop(self):
        self.tasks["routine"]["writes"] = ["work/SHOT"]
        self.cli("init", "-")
        self.cli("start", "routine", "a")
        self.cli("start", "hearth", "b", ok=False)
        self.cli("pause", "routine", "requested")
        self.cli("start", "hearth", "b")
        self.cli("pause", "all", "stop")
        self.cli("start", "routine", "a", ok=False)
        self.cli("resume", "all", "continue")
        self.assertEqual(self.snapshot()["rows"]["routine"]["state"], "PAUSED")
        self.tasks["routine"]["writes"] = ["other"]
        self.cli("revise", "-", "separate paths")
        self.cli("resume", "routine", "restart")
        self.cli("start", "routine", "a")
        self.cli("start", "hearth", "a", ok=False)
        self.plan["slots"] = 1
        self.cli("revise", "-", "one worker")
        self.cli("start", "hearth", "b", ok=False)
        self.cli("verify", "routine")
        self.cli("start", "hearth", "b", ok=False)

    def test_revise_keeps_unrelated_work_and_history(self):
        self.cli("init", "-")
        self.accept("hearth")
        self.cli("start", "routine", "a")
        self.tasks["hearth"]["priority"] = 5
        self.cli("revise", "-", "priority only")
        self.assertEqual(self.snapshot()["rows"]["hearth"]["state"], "PASSED")
        self.tasks["hearth"]["accept"] = "change the light"
        self.cli("revise", "-", "new scene")
        s = self.snapshot()
        self.assertEqual(s["revision"], 3)
        self.assertEqual(s["rows"]["hearth"]["state"], "STALE")
        self.assertEqual(s["rows"]["routine"]["owner"], "a")
        self.tasks["routine"]["accept"] = "superseded"
        self.cli("revise", "-", "still running", ok=False)
        self.plan["level"] = "Release"
        self.cli("revise", "-", "escalate", ok=False)
        self.assertEqual(self.snapshot(), s)
        self.assertIn("new scene", self.cli("history"))

    def test_charges_survive_resume_and_cannot_repeat(self):
        self.cli("init", "-")
        self.cli("start", "routine", "a")
        self.cli("start", "hearth", "b")
        self.cli("reserve", "routine", "voice-1", "7")
        self.cli("reserve", "hearth", "voice-2", "4", ok=False)
        self.cli("verify", "routine", ok=False)
        self.cli("block", "routine", "unknown response")
        self.cli("resume", "routine", "retry", ok=False)
        self.cli("settle", "voice-1", "6", "receipt-15")
        self.cli("settle", "voice-1", "6", "duplicate", ok=False)
        self.cli("resume", "routine", "retrieved")
        self.cli("reserve", "hearth", "voice-1", "4", ok=False)
        self.cli("reserve", "hearth", "voice-2", "4")
        self.assertIn("已付 6，預留 4", self.cli("status"))
        self.cli("init", "-", run="second")
        self.cli("start", "routine", "c", run="second")
        self.cli("reserve", "routine", "voice-1", "1", run="second", ok=False)
        self.assertEqual(json.loads(self.cli("show", run="second"))["requests"], {})

    def test_retry_limit(self):
        self.cli("init", "-")
        for i in range(3):
            self.cli("start", "routine", "qa")
            self.cli("fail", "routine", "no improvement")
            self.cli("resume", "routine", "different seed", ok=i < 2)
        self.cli("diagnose", "routine", "isolated invalid fixture, verify with saved baseline")
        self.assertEqual(self.snapshot()["rows"]["routine"]["state"], "READY")

    def test_downstream_requires_current_inputs(self):
        self.cli("init", "-")
        self.accept("routine")
        self.accept("hearth")
        self.cli("start", "journey", "tester")
        self.cli("verify", "journey")
        (self.root / "routine").unlink()
        self.cli("pass", "journey", "hearth", ok=False)
        self.cli("audit", ok=False)
        self.cli("block", "journey", "upstream missing")
        self.cli("audit")
        s = self.snapshot()
        self.assertEqual(s["rows"]["hearth"]["state"], "PASSED")
        self.assertEqual(s["rows"]["journey"]["state"], "STALE")
        self.assertEqual(s["rows"]["routine"]["state"], "STALE")

    def test_sample_contract_is_unfunded(self):
        plan = str(SKILL / "references/example.json")
        self.cli("init", plan)
        self.cli("start", "routine", "worker")
        self.cli("reserve", "routine", "unapproved", "1", ok=False)
        self.cli("pause", "all", "stopped")
        self.cli("start", "hearth", "b", ok=False)
        self.cli("gate", ok=False)


if __name__ == "__main__":
    unittest.main()
