import unittest
from nexusops.workflow import build_workflow
from nexusops.temporal_graph import TemporalGraph

class Client:
    def embed(self,texts): return [[1.,0.] for _ in texts]
    def diagnose(self,evidence,services):
        return {"status":"hypothesis","service":"db","reason":"observed shift","evidence_ids":[evidence[0]["id"]]}
class IntegrationTests(unittest.TestCase):
    def test_graph_routing_from_mcp_ranked_evidence(self):
        ranks=[{"metric":"db_cpu","service":"db","score":9.,"before_median":1.,"after_median":10.},{"metric":"web_cpu","service":"web","score":2.,"before_median":1.,"after_median":3.}]
        edge={"source":"db","target":"web","valid_from":0,"valid_to":None,"observed_at":0}
        app=build_workflow(Client(),graph=TemporalGraph([edge]))
        result=app.invoke({"ranks":ranks,"cutoff":5,"observed_at":10})
        self.assertEqual(result["route"],"graph_hybrid")
        self.assertEqual(result["diagnosis"]["service"],"db")
        self.assertEqual(result["trace"],["telemetry","retrieve","diagnose","verify"])
        self.assertEqual(result["selected"][0]["service"],"db")
    def test_no_topology_falls_back(self):
        rows=[{"time":i,"db_cpu":10 if i<6 else 90} for i in range(12)]
        result=build_workflow(Client()).invoke({"rows":rows,"cutoff":6})
        self.assertEqual(result["route"],"hybrid")
