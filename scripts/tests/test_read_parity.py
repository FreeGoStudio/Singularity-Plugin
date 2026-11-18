import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("read_parity", ROOT / "scripts/check-plane-parity.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ReadParityTests(unittest.TestCase):
    def test_same_ids_do_not_imply_same_response_or_pagination(self):
        result = probe.compare_values([{"id": "one", "name": "old"}],
                                      {"results": [{"id": "one", "name": "new"}]})
        self.assertTrue(result["same_sample_ids"])
        self.assertFalse(result["exact_sample_equal"])
        self.assertFalse(result["pagination_equivalent"])

    def test_detail_difference_reports_fields_without_data(self):
        result = probe.compare_values({"id": "private-id", "name": "private-name", "sort_order": None},
                                      {"id": "private-id", "name": "changed-name"})
        self.assertEqual(result["legacy_only_fields"], ["sort_order"])
        self.assertEqual(result["different_shared_fields"], ["name"])
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("changed-name", json.dumps(result))

    def test_tool_error_is_classified_without_server_text(self):
        result = SimpleNamespace(isError=True, content=[SimpleNamespace(type="text", text="HTTP 403 private details")])
        with self.assertRaisesRegex(ValueError, "^permission_denied$"):
            probe.payload(result)

    def test_unstructured_success_is_not_silently_an_empty_list(self):
        result = SimpleNamespace(isError=False, structuredContent=None,
                                 content=[SimpleNamespace(type="text", text="Unsupported action parameter")])
        with self.assertRaisesRegex(ValueError, "^unexpected_response_shape$"):
            probe.payload(result)

    def test_legacy_result_wrapper_preserves_records(self):
        result = SimpleNamespace(isError=False, structuredContent={"result": [{"id": "one"}]}, content=[])
        self.assertEqual(probe.payload(result), [{"id": "one"}])


if __name__ == "__main__":
    unittest.main()
