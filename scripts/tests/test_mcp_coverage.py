import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("coverage_check", ROOT / "scripts/verify-mcp-coverage.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.contracts = json.loads((check.ROOT / "tool-contracts.json").read_text(encoding="utf-8"))
        self.coverage = json.loads((check.ROOT / "coverage.json").read_text(encoding="utf-8"))

    def verify(self, coverage):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for name, value in [("tool-contracts", self.contracts), ("coverage", coverage)]:
                (path / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")
            check.verify(path)

    def test_complete_baseline(self):
        self.verify(self.coverage)

    def test_omitted_legacy_operation_is_rejected(self):
        changed = copy.deepcopy(self.coverage)
        changed["legacy_operations"].pop()
        with self.assertRaises(AssertionError):
            self.verify(changed)

    def test_gateway_capability_cannot_be_lost(self):
        changed = copy.deepcopy(self.coverage)
        changed["gateway_tools_to_preserve"].remove("review_wbs")
        with self.assertRaises(AssertionError):
            self.verify(changed)

    def test_unverified_candidate_cannot_be_marked_equivalent(self):
        changed = copy.deepcopy(self.coverage)
        next(row for row in changed["legacy_operations"] if row["gateway_candidates"])["parity_verified"] = True
        with self.assertRaises(AssertionError):
            self.verify(changed)


if __name__ == "__main__":
    unittest.main()
