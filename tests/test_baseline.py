import unittest
from nexusops.baseline import rank_metrics, evaluate

class BaselineTests(unittest.TestCase):
    def test_fault_ranked_first(self):
        rows = [{"time": i, "db_cpu": 10+i%2 if i<6 else 90+i%2,
                 "web_cpu": 20+i%2} for i in range(12)]
        result = rank_metrics(rows, 6)
        self.assertEqual(result[0]["metric"], "db_cpu")
        self.assertEqual(result[0]["service"], "db")
        self.assertGreater(result[0]["score"], 0)
        self.assertEqual(result[-1]["score"], 0)

    def test_missing_windows_rejected(self):
        with self.assertRaises(ValueError):
            rank_metrics([{"time": 1, "db_cpu": 10}], 2)

    def test_metrics_and_misses(self):
        result = evaluate({"a": ["db","web"], "b": ["web","db"], "c": []},
                          {"a":"db", "b":"db", "c":"db"})
        self.assertAlmostEqual(result["hit@1"], 1/3)
        self.assertAlmostEqual(result["hit@3"], 2/3)
        self.assertAlmostEqual(result["mrr"], .5)
        self.assertEqual(result["cases"], 3)

    def test_missing_predictions_count_as_misses(self):
        self.assertEqual(evaluate({}, {"x":"db"})["mrr"], 0)
        
    def test_nonfinite_values_are_ignored(self):
        rows = [{"time": i, "db_cpu": float("nan"), "web_cpu": i%2} for i in range(12)]
        self.assertEqual([r["metric"] for r in rank_metrics(rows, 6)], ["web_cpu"])

if __name__ == "__main__":
    unittest.main()

