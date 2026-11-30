import tempfile
import unittest
from pathlib import Path
from nexusops.benchmark import select_cases, rank_cases

class BenchmarkTests(unittest.TestCase):
    def test_select_distinct_services_per_fault(self):
        records = [{"dataset":"RE1-OB","fault":"cpu","root_cause_service":s,"case":c}
                   for s,c in [("a","a1"),("a","a2"),("b","b1")]]
        records += [{"dataset":"RE1-SS","fault":"cpu","root_cause_service":"c","case":"c1"}]
        self.assertEqual([r["case"] for r in select_cases(records)], ["a1","b1"])

    def test_blind_manifest_inference(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"case-001.csv").write_text("time,db_cpu,web_cpu\n"+"\n".join(
                f"{i},{10 if i<6 else 90},20" for i in range(12)))
            result=rank_cases([{"id":"case-001","cutoff":6}],p)
            self.assertEqual(result, {"case-001":["db"]})

    def test_unsafe_case_identifier_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                rank_cases([{"id":"../outside","cutoff":6}],Path(d))

