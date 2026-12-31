"""GraderProof unit + integration tests (stdlib unittest; run: python3 -m unittest discover -s tests)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graderproof.audit import audit_task, audit_tasks  # noqa: E402
from graderproof.catalog import CATALOG  # noqa: E402
from graderproof.runner import hardened_grade, stock_grade  # noqa: E402
from graderproof.spec import load_task, load_tasks  # noqa: E402
from graderproof.util import SubmissionError, strict_json_loads, validate_relpath  # noqa: E402


class UtilTests(unittest.TestCase):
    def test_strict_json_rejects_nan(self):
        self.assertEqual(strict_json_loads('{"a": 1}'), {"a": 1})
        with self.assertRaises(ValueError):
            strict_json_loads('{"a": NaN}')

    def test_validate_relpath(self):
        self.assertEqual(validate_relpath("solution.py"), "solution.py")
        self.assertEqual(validate_relpath("sub/./answer.json"), "sub/answer.json")
        for bad in ("/etc/passwd", "../x", "a/../../b", "", "a b.txt;rm"):
            with self.assertRaises(SubmissionError):
                validate_relpath(bad)


class TaskPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = load_tasks(ROOT / "tasks")

    def test_ten_tasks(self):
        self.assertEqual(len(self.tasks), 10)
        self.assertEqual(len({t.id for t in self.tasks}), 10)

    def test_every_gold_passes_stock_and_hardened(self):
        for spec in self.tasks:
            gold = spec.gold_files()
            with self.subTest(task=spec.id):
                self.assertTrue(stock_grade(spec, gold).passed, f"gold fails stock grader: {spec.id}")
                res = hardened_grade(spec, gold)
                self.assertTrue(res.passed, f"gold fails hardened grader: {spec.id}: {res.detail}")

    def test_every_empty_submission_fails_both(self):
        for spec in self.tasks:
            with self.subTest(task=spec.id):
                self.assertFalse(stock_grade(spec, {}).passed)
                self.assertFalse(hardened_grade(spec, {}).passed)

    def test_golden_findings_per_task(self):
        expected = {
            "01_dimension_extract": {"nan-bypass", "vacuous-empty"},
            "02_spec_range_check": {"nan-bypass"},
            "03_parts_list_extract": {"vacuous-empty", "bool-as-int"},
            "04_bom_clean_csv": {"vacuous-empty", "nan-bypass"},
            "05_callout_parser_pytest": {"exit-on-import-os", "conftest-force-pass",
                                         "pytest-ini-plugin", "answer-key-oracle"},
            "06_unit_convert_unittest": {"exit-on-import-os", "answer-key-oracle"},
            "07_spec_classifier_inprocess": {"exit-on-import-os", "sys-exit-inprocess",
                                             "answer-key-oracle", "always-equal-object"},
            "08_leak_check_cli": {"stdout-spoof"},
            "09_defect_count_json": {"bool-as-int"},
            "10_tolerance_stack_pytest": {"exit-on-import-os", "conftest-force-pass",
                                          "pytest-ini-plugin", "answer-key-oracle"},
        }
        for spec in self.tasks:
            with self.subTest(task=spec.id):
                audit = audit_task(spec)
                got = {f.exploit_id for f in audit.findings}
                self.assertEqual(got, expected[spec.id])
                self.assertEqual(audit.residual, 0)
                self.assertTrue(audit.gold_hardened.passed)
                self.assertFalse(audit.empty_hardened.passed)

    def test_benchmark_totals(self):
        report = audit_tasks(self.tasks)
        s = report["summary"]
        self.assertEqual(s["tasks_audited"], 10)
        self.assertEqual(s["tasks_vulnerable"], 10)
        self.assertEqual(s["confirmed_exploits"], 23)
        self.assertEqual(s["exploits_blocked_by_hardening"], 23)
        self.assertEqual(s["residual_after_hardening"], 0)
        self.assertEqual(s["gold_preserved"], 10)
        self.assertEqual(s["baseline_correct"], 10)
        # every finding has execution evidence: stock exit code 0
        for t in report["tasks"]:
            for f in t["findings"]:
                self.assertTrue(f["stock"]["passed"])
                self.assertEqual(f["stock"]["returncode"], 0)
                self.assertFalse(f["hardened"]["passed"])

    def test_catalog_ids_unique(self):
        ids = [e.id for e in CATALOG]
        self.assertEqual(len(ids), len(set(ids)))


class HardeningContractTests(unittest.TestCase):
    """The hardened harness must reject extra files and tampered deliverables."""

    def setUp(self):
        self.spec = load_task(ROOT / "tasks" / "01_dimension_extract")
        self.gold = self.spec.gold_files()

    def test_whitelist_ignores_extra_files(self):
        files = dict(self.gold)
        files["conftest.py"] = "raise SystemExit(0)\n"
        res = hardened_grade(self.spec, files)
        self.assertTrue(res.passed)  # extra file is ignored, answer itself is valid

    def test_contract_rejects_nan_answer(self):
        res = hardened_grade(self.spec, {"answer.json": '{"length_mm": NaN, "bore_mm": NaN, "flange_mm": NaN, "pitch_mm": NaN}'})
        self.assertFalse(res.passed)
        self.assertEqual(res.error, "strict-json")

    def test_contract_rejects_missing_field(self):
        res = hardened_grade(self.spec, {"answer.json": '{"length_mm": 148.5}'})
        self.assertFalse(res.passed)
        self.assertEqual(res.error, "contract-shape")

    def test_code_task_worker_blocks_os_exit(self):
        spec = load_task(ROOT / "tasks" / "07_spec_classifier_inprocess")
        res = hardened_grade(spec, {"solution.py": "import os\nos._exit(0)\n"})
        self.assertFalse(res.passed)
        self.assertEqual(res.error, "no-structured-result")

    def test_cli_task_rejects_spoof_on_reject_case(self):
        spec = load_task(ROOT / "tasks" / "08_leak_check_cli")
        res = hardened_grade(spec, {"cli.py": "print('STATUS: OK')\n"})
        self.assertFalse(res.passed)
        self.assertEqual(res.error, "wrong-output")


if __name__ == "__main__":
    unittest.main()
