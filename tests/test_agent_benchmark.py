import unittest
from nexusops.agent_benchmark import score
class AgentBenchmarkTests(unittest.TestCase):
    def test_abstention_and_missing_case_are_misses(self):
        cases={"a":{"diagnosis":{"status":"hypothesis","service":"db"},"seconds":2.},
               "b":{"diagnosis":{"status":"abstain"},"seconds":4.}}
        result=score(cases,{"a":"db","b":"web","c":"cache"})
        self.assertAlmostEqual(result["hit@1"],1/3)
        self.assertAlmostEqual(result["coverage"],1/3)
        self.assertEqual(result["mean_seconds"],3.)
