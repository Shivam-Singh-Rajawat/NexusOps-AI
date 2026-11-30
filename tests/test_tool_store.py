import json
import tempfile
import unittest
from pathlib import Path
from nexusops.tool_store import TelemetryStore

class ToolStoreTests(unittest.TestCase):
    def test_authorized_case_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text(json.dumps([{"id":"case-001","cutoff":6}]))
            (root/"case-001.csv").write_text("time,db_cpu,web_cpu\n"+"\n".join(
                f"{i},{10 if i<6 else 90},20" for i in range(12)))
            (root/"labels.json").write_text('{"case-001":"db"}')
            store=TelemetryStore(root)
            self.assertEqual(store.cases(),["case-001"])
            self.assertEqual(store.rank("case-001")[0]["service"],"db")
            with self.assertRaises(ValueError):
                store.rank("../labels")
            with self.assertRaises(ValueError):
                store.rank("case-002")
            with self.assertRaises(ValueError):
                store.rank("case-001",1000)

