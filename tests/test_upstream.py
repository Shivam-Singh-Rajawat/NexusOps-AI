import unittest
from nexusops.tagr import adaptive_retrieve
from nexusops.temporal_graph import TemporalGraph
class UpstreamRetrievalTests(unittest.TestCase):
    def test_leaf_service_can_retrieve_upstream_observations(self):
        graph=TemporalGraph([{"source":"web","target":"db","valid_from":0,"valid_to":None,"observed_at":1}])
        docs=[{"id":"a","service":"unrelated","text":"timeout","observed_at":2},{"id":"b","service":"web","text":"timeout","observed_at":2}]
        r=adaptive_retrieve("timeout",docs,graph,"db",3,3,lambda texts:[[1.,0.] for _ in texts],2)
        self.assertEqual(r["route"],"graph_hybrid")
        self.assertEqual(r["evidence"][0]["id"],"b")
        self.assertEqual(graph.neighbors("db",3,3),{})
