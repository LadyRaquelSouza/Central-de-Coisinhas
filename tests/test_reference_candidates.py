import unittest
from pathlib import Path
from central_de_coisinhas.contracts import decode_contract


class ReferenceCandidateTests(unittest.TestCase):
    def test_candidates_decode_and_are_restrictive_only(self):
        root = Path(__file__).resolve().parents[1] / "contracts" / "candidates"
        for name in ("garuda", "garuda-kde", "garuda-dr460nized"):
            with self.subTest(name=name):
                contract = decode_contract((root / (name + ".json")).read_bytes())
                self.assertEqual(contract.contract_id, name)
                self.assertEqual(contract.distribution_id, "garuda")
                self.assertEqual(contract.schema_version, 2)
                self.assertTrue(contract.provenance)
                self.assertEqual(contract.dependencies, ())
