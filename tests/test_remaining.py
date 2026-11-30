import tempfile, unittest
from pathlib import Path
from nexusops.incident_store import IncidentStore
from nexusops.recovery import simulate_recovery

class RemainingTests(unittest.TestCase):
    def test_reviewed_memory_is_not_automatic(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=IncidentStore(Path(tmp)/"incidents.sqlite")
            ident=store.create("case-001",{"mode":"agentic","diagnosis":{"status":"hypothesis","service":"db"}})
            self.assertEqual(store.reviewed("case-001"),[])
            store.review(ident,"accepted","Operator reviewed the evidence")
            self.assertEqual(store.reviewed("case-001")[0]["review"]["decision"],"accepted")
            self.assertEqual(store.reviewed("case-002"),[])
            with self.assertRaises(ValueError):store.review("unknown","accepted","review")
    def test_recovery_requires_explicit_approval_and_rolls_back(self):
        self.assertEqual(simulate_recovery(approved=False)["status"],"approval_required")
        result=simulate_recovery(approved=True)
        self.assertEqual(result["status"],"recovered")
        self.assertTrue(result["after"]["healthy"])
        result=simulate_recovery(approved=True, persistent_fault=True)
        self.assertEqual(result["status"],"rolled_back")
        self.assertEqual(result["before"],result["after"])
