import unittest
from nexusops.workflow import build_workflow

class FakeLocalModel:
    model="test-only"
    embedding_model="test-only"
    def embed(self, texts):
        return [[1.,0.] for t in texts]
    def diagnose(self,evidence,services):
        return {"status":"hypothesis","service":"db","reason":"db metric changed",
                "evidence_ids":[evidence[0]["id"]]}

class WorkflowTests(unittest.TestCase):
    def test_workflow_produces_evidence_linked_hypothesis(self):
        rows=[{"time":i,"db_cpu":10 if i<6 else 90,"web_cpu":20} for i in range(12)]
        app=build_workflow(FakeLocalModel())
        self.assertIsNotNone(app)
        result=app.invoke({"rows":rows,"cutoff":6})
        self.assertEqual(result["diagnosis"]["service"],"db")
        self.assertEqual(result["diagnosis"]["status"],"hypothesis")
        self.assertEqual(result["trace"],["telemetry","retrieve","diagnose","verify"])
    def test_no_anomaly_skips_model(self):
        rows=[{"time":i,"db_cpu":10} for i in range(12)]
        app=build_workflow(FakeLocalModel())
        self.assertIsNotNone(app)
        result=app.invoke({"rows":rows,"cutoff":6})
        self.assertEqual(result["diagnosis"]["status"],"abstain")
        self.assertEqual(result["trace"],["telemetry","verify"])

