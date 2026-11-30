import unittest
from nexusops.llamacpp import LlamaCpp
from nexusops.workflow import build_workflow
class EvidenceRankingTests(unittest.TestCase):
    def test_numeric_evidence_keeps_strongest_metric(self):
        class Client(LlamaCpp):
            def embed(self,texts):return [[1.,0.] for _ in texts]
            def _post(self,port,path,body):
                import json
                rows=json.loads(body["messages"][1]["content"])
                self.rows=rows
                strongest=max(rows,key=lambda r:r.get("anomaly_score",0))
                return {"choices":[{"message":{"content":json.dumps({"evidence_id":strongest["id"]})}}]}
        model=Client()
        ranks=[{"metric":f"svc{i}_cpu","service":f"svc{i}","score":100-i*5,"before_median":1.,"after_median":2.} for i in range(20)]
        result=build_workflow(model).invoke({"ranks":ranks,"cutoff":5,"observed_at":10})
        self.assertEqual(model.rows[0]["anomaly_score"],100)
        self.assertEqual(result["diagnosis"]["service"],"svc0")
