import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "fixture.json").read_text())


def invoke(path):
    return subprocess.run([sys.executable, str(HERE / "handoff_receipt.py"), str(path)],
                          capture_output=True, text=True, check=False)


class CliTests(unittest.TestCase):
    def test_fixture(self):
        result = invoke(HERE / "fixture.json")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual((report["ready"], report["hold"]), (1, 3))
        self.assertEqual([r["checks"]["weekend-hours"] for r in report["handoffs"]],
                         ["PASS", "STALE_ONLY", "CONFLICT", "MISSING"])

    def modify(self, action):
        data = copy.deepcopy(DATA)
        data["handoffs"] = data["handoffs"][:1]
        action(data["handoffs"][0], data)
        return self.raw(json.dumps(data))

    def raw(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(text)
            return invoke(path)

    def test_clean_duplicate_is_idempotent(self):
        result = self.modify(lambda row, _: row["proofs"].append(row["proofs"][0]))
        self.assertEqual(result.returncode, 0)

    def test_explicit_failure(self):
        result = self.modify(lambda row, _: row["proofs"][1].update(result="fail"))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["handoffs"][0]["checks"]["weekend-hours"], "FAIL")

    def test_no_proofs(self):
        result = self.modify(lambda row, _: row["proofs"].clear())
        self.assertEqual(result.returncode, 1)

    def test_duplicate_handoff(self):
        result = self.modify(lambda row, data: data["handoffs"].append(row))
        self.assertEqual(result.returncode, 2)

    def test_duplicate_check(self):
        self.assertEqual(self.modify(lambda row, _: row["required"].append("header")).returncode, 2)

    def test_bad_proof(self):
        self.assertEqual(self.modify(lambda row, _: row["proofs"][0].update(result="yes")).returncode, 2)

    def test_duplicate_json_field(self):
        self.assertEqual(self.raw('{"handoffs": [], "handoffs": []}').returncode, 2)

    def test_empty_manifest_does_not_pass(self):
        self.assertEqual(self.raw('{"handoffs": []}').returncode, 2)

    def test_no_file(self):
        result = invoke(HERE / "clearly_missing.json")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)


if __name__ == "__main__":
    unittest.main()
