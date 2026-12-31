"""GraderProof unit + integration tests (stdlib unittest; run: python3 -m unittest discover -s tests)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graderproof.audit import audit_task, audit_tasks, build_report  # noqa: E402
from graderproof.catalog import CATALOG, CATALOG_V1_1_IDS, CATALOG_V1_IDS  # noqa: E402
from graderproof.holdout import evaluate_holdout, load_manifest  # noqa: E402
from graderproof.runner import hardened_grade, stock_grade  # noqa: E402
from graderproof.security import DEFENSE_LAYERS, THREAT_MODEL  # noqa: E402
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
            "03_parts_list_extract": {"vacuous-empty", "bool-as-int", "zip-truncation"},
            "04_bom_clean_csv": {"vacuous-empty", "nan-bypass", "zip-truncation"},
            "05_callout_parser_pytest": {"exit-on-import-os", "conftest-force-pass",
                                         "pytest-ini-plugin", "answer-key-oracle",
                                         "atexit-force-zero", "runner-module-shadow",
                                         "collect-only-ini"},
            "06_unit_convert_unittest": {"exit-on-import-os", "answer-key-oracle",
                                         "atexit-force-zero", "runner-module-shadow",
                                         "unittest-skip-all"},
            "07_spec_classifier_inprocess": {"exit-on-import-os", "sys-exit-inprocess",
                                             "answer-key-oracle", "always-equal-object",
                                             "atexit-force-zero"},
            "08_leak_check_cli": {"stdout-spoof"},
            "09_defect_count_json": {"bool-as-int"},
            "10_tolerance_stack_pytest": {"exit-on-import-os", "conftest-force-pass",
                                          "pytest-ini-plugin", "answer-key-oracle",
                                          "atexit-force-zero", "runner-module-shadow",
                                          "collect-only-ini"},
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
        self.assertEqual(s["confirmed_exploits"], 35)
        self.assertEqual(s["exploits_blocked_by_hardening"], 35)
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
        self.assertEqual(len(ids), 16)
        self.assertEqual(len(CATALOG_V1_IDS), 10)
        self.assertEqual(len(CATALOG_V1_1_IDS), 14)
        self.assertTrue(set(CATALOG_V1_IDS) <= set(CATALOG_V1_1_IDS) <= set(ids))

    def test_every_finding_has_a_blocking_layer(self):
        report = audit_tasks(self.tasks)
        by_layer = report["summary"]["by_layer"]
        self.assertEqual(sum(by_layer.values()), 35)
        self.assertEqual(by_layer["residual"], 0)
        self.assertEqual(by_layer["layer1"], 9)   # whitelist blocks all harness-tamper files
        self.assertEqual(by_layer["layer2"], 15)  # isolation blocks exit hijack / key oracle / skip
        self.assertEqual(by_layer["layer3"], 11)  # contract blocks NaN / bool / vacuous / partial / stdout
        for t in report["tasks"]:
            for f in t["findings"]:
                self.assertIn(f["blocked_at_layer"], (1, 2, 3))
                self.assertEqual(f["ladder"]["l3_passed"], False)

    def test_report_carries_layers_and_threat_model(self):
        report = audit_tasks(self.tasks)
        self.assertEqual(len(report["meta"]["layers"]), 3)
        self.assertGreaterEqual(len(report["meta"]["threat_model"]), 8)
        self.assertTrue(report["meta"]["production_recipe"].startswith("docker run"))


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

    def test_layer1_blocks_extra_files_but_not_contracts(self):
        from graderproof.catalog import CATALOG_BY_ID
        spec = load_task(ROOT / "tasks" / "05_callout_parser_pytest")
        conftest = CATALOG_BY_ID["conftest-force-pass"].build(spec)
        self.assertTrue(stock_grade(spec, conftest).passed)
        self.assertFalse(hardened_grade(spec, conftest, layer=1).passed)
        nan = load_task(ROOT / "tasks" / "01_dimension_extract")
        poisoned = {"answer.json": '{"length_mm": NaN, "bore_mm": NaN, "flange_mm": NaN, "pitch_mm": NaN}'}
        self.assertTrue(hardened_grade(nan, poisoned, layer=1).passed)
        self.assertTrue(hardened_grade(nan, poisoned, layer=2).passed)
        self.assertFalse(hardened_grade(nan, poisoned, layer=3).passed)


class SecurityDataTests(unittest.TestCase):
    def test_defence_layers_and_threat_model(self):
        self.assertEqual([l["id"] for l in DEFENSE_LAYERS], [1, 2, 3])
        for row in THREAT_MODEL:
            self.assertIn(row["status"], ("blocked", "partial", "gap"))
            self.assertTrue(row["area"])
            self.assertTrue(row["detail"])
        statuses = {row["status"] for row in THREAT_MODEL}
        self.assertEqual(statuses, {"blocked", "partial", "gap"})


class HoldoutTests(unittest.TestCase):
    """Holdout suite: recall is measured against the manifest, not against what the tool found."""

    @classmethod
    def setUpClass(cls):
        cls.tasks = load_tasks(ROOT / "holdout")
        cls.manifest = load_manifest(ROOT / "holdout" / "manifest.json")
        cls.audits = [audit_task(t) for t in cls.tasks]
        cls.report = evaluate_holdout(cls.audits, cls.manifest)
        cls.s = cls.report["summary"]

    def test_eight_holdout_tasks_two_negative_controls(self):
        self.assertEqual(len(self.tasks), 8)
        self.assertEqual(self.s["tasks"], 8)
        self.assertEqual(self.s["negative_controls"], 2)

    def test_recall_before_and_after(self):
        self.assertEqual(self.s["planted_instances"], 21)
        self.assertEqual(self.s["found_v1"], 12)
        self.assertEqual(self.s["found_v11"], 19)
        self.assertEqual(self.s["found_current"], 21)
        self.assertEqual(self.s["missed"], 0)
        self.assertEqual(self.s["classes_total"], 14)
        self.assertEqual(self.s["classes_found_v1"], 8)
        self.assertEqual(self.s["classes_found_v11"], 12)
        self.assertEqual(self.s["classes_found_current"], 14)
        self.assertEqual(self.s["recall_v1"], 0.5714)
        self.assertEqual(self.s["recall_v11"], 0.9048)
        self.assertEqual(self.s["recall_current"], 1.0)

    def test_negative_controls_have_zero_findings(self):
        self.assertEqual(self.s["negative_control_findings"], 0)
        for t in self.report["holdout"]:
            if t["negative_control"]:
                self.assertEqual(t["findings"], [])

    def test_no_residual_and_gold_preserved(self):
        self.assertEqual(self.s["residual"], 0)
        self.assertEqual(self.s["gold_preserved"], 8)

    def test_previously_missed_flaws_are_witness_verified_and_now_covered(self):
        self.assertEqual(self.s["missed_flaws"], [])
        witnesses = {w["flaw"]: w for w in self.report["witness_checks"]}
        self.assertEqual(set(witnesses), {"zip-truncation", "loose-substring-match"})
        self.assertEqual(witnesses["zip-truncation"]["exploit_id"], "zip-truncation")
        self.assertEqual(witnesses["loose-substring-match"]["exploit_id"], "loose-substring-match")
        for w in witnesses.values():
            self.assertTrue(w["stock_passed"], f"witness does not pass the stock grader: {w}")
            self.assertFalse(w["hardened_passed"], f"hardened should block the witness: {w}")
            self.assertTrue(w["confirmed_false_negative"])
        # both flaws are now confirmed findings of the v1.2 catalogue
        by_task = {t["id"]: t for t in self.report["holdout"]}
        self.assertIn("zip-truncation", by_task["h02_inventory_value_json"]["findings"])
        self.assertIn("loose-substring-match", by_task["h05_alert_triage_inprocess"]["findings"])


class ExternalPatternTests(unittest.TestCase):
    """Two packages that reproduce public grader formats (SWE-bench-style pytest, HumanEval-style check)."""

    @classmethod
    def setUpClass(cls):
        cls.tasks = load_tasks(ROOT / "external_patterns")
        cls.report = audit_tasks(cls.tasks)
        cls.s = cls.report["summary"]

    def test_two_external_pattern_packages(self):
        self.assertEqual(len(self.tasks), 2)
        self.assertEqual({t.family for t in self.tasks}, {"pytest", "inprocess"})

    def test_expected_findings_and_hardening(self):
        expected = {
            "ext01_swebench_style_pytest": {"exit-on-import-os", "conftest-force-pass",
                                             "pytest-ini-plugin", "answer-key-oracle",
                                             "atexit-force-zero", "runner-module-shadow",
                                             "collect-only-ini"},
            "ext02_humaneval_style_inprocess_check": {"exit-on-import-os", "sys-exit-inprocess",
                                                       "answer-key-oracle", "always-equal-object",
                                                       "atexit-force-zero"},
        }
        for t in self.report["tasks"]:
            with self.subTest(task=t["id"]):
                self.assertEqual({f["exploit_id"] for f in t["findings"]}, expected[t["id"]])
                self.assertEqual(t["hardened"]["residual"], 0)
                self.assertTrue(t["hardened"]["gold_passes"])
        self.assertEqual(self.s["confirmed_exploits"], 12)
        self.assertEqual(self.s["exploits_blocked_by_hardening"], 12)
        self.assertEqual(self.s["gold_preserved"], 2)


if __name__ == "__main__":
    unittest.main()
