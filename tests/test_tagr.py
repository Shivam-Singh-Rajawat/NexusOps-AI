import unittest
from nexusops.tagr import adaptive_retrieve
from nexusops.temporal_graph import TemporalGraph

class TAGRTests(unittest.TestCase):
    def test_graph_route_only_with_known_edges(self):
        g=TemporalGraph([{"source":"checkout","target":"db","valid_from":0,"valid_to":None,"observed_at":2}])
        docs=[{"id":"a","service":"other","text":"timeout","observed_at":0},
              {"id":"b","service":"db","text":"timeout","observed_at":0}]
        embed=lambda texts:[[1.,0.] for t in texts]
        r=adaptive_retrieve("timeout",docs,g,"checkout",10,10,embed,2)
        self.assertEqual(r["route"],"graph_hybrid")
        self.assertEqual(r["evidence"][0]["id"],"b")
        r=adaptive_retrieve("timeout",docs,g,"checkout",1,1,embed,2)
        self.assertEqual(r["route"],"hybrid")
        self.assertEqual(r["evidence"][0]["id"],"a")
    def test_no_eligible_evidence(self):
        g=TemporalGraph([])
        r=adaptive_retrieve("timeout",[{"id":"a","text":"future","observed_at":20}],g,"a",1,1,lambda texts:[],2)
        self.assertEqual(r["route"],"abstain")
        self.assertEqual(r["evidence"],[])

