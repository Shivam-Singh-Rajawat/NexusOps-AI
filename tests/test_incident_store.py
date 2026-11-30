import tempfile
import unittest
from pathlib import Path
from nexusops.incident_store import IncidentStore

class IncidentStoreTests(unittest.TestCase):
    def test_roundtrip_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"incidents.sqlite"
            store=IncidentStore(path)
            ident=store.create("case-001",{"status":"hypothesis","service":"db","evidence":["metric-1"]})
            self.assertIsInstance(ident,str)
            restored=IncidentStore(path).get(ident)
            self.assertEqual(restored["findings"]["service"],"db")
            self.assertEqual(restored["case_id"],"case-001")
            self.assertEqual(IncidentStore(path).recent()[0]["id"],ident)
    def test_unknown_id_and_invalid_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=IncidentStore(Path(tmp)/"incidents.sqlite")
            self.assertIsNone(store.get("missing"))
            with self.assertRaises(ValueError):
                store.recent(10000)

