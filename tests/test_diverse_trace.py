import unittest
from nexusops.trace_benchmark import select_trace_cases
class DiverseSelectionTests(unittest.TestCase):
    def test_balanced_disjoint_services_and_repetitions(self):
        rows=[{"case":f"{s}_{f}_{r}","dataset":"RE2-OB","has_traces":True,"n_traces":10,"root_cause_service":s,"fault":f,"repetition":r} for s in ["a","b","c"] for f in ["cpu","mem","disk"] for r in [1,2,3]]
        train=select_trace_cases(rows,1,3)
        held=select_trace_cases(rows,3,3)
        self.assertEqual(len(train),9)
        self.assertEqual(len(held),9)
        self.assertEqual({x["root_cause_service"] for x in train},{"a","b","c"})
        self.assertFalse({x["case"] for x in train}&{x["case"] for x in held})
