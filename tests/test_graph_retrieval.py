import unittest
from nexusops.graph_retrieval import graph_retrieve
from nexusops.temporal_graph import TemporalGraph

class GraphRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.graph=TemporalGraph([{"source":"checkout","target":"db","valid_from":0,"valid_to":None,"observed_at":0},
                                  {"source":"checkout","target":"cache","valid_from":0,"valid_to":None,"observed_at":20}])
        self.docs=[{"id":"a","service":"frontend","text":"error","observed_at":0},
                   {"id":"b","service":"db","text":"error","observed_at":0},
                   {"id":"c","service":"cache","text":"error","observed_at":0},
                   {"id":"d","service":"db","text":"future diagnosis","observed_at":30}]
        self.embed=lambda texts:[[1.,0.] for t in texts]
    def test_graph_boost_and_temporal_filter(self):
        r=graph_retrieve("error",self.docs,self.graph,"checkout",10,10,self.embed,k=3)
        self.assertEqual(r[0]["id"],"b")
        self.assertEqual(r[0]["distance"],1)
        self.assertNotIn("d",[x["id"] for x in r])
        self.assertIsNone(next(x for x in r if x["id"]=="c")["distance"])
    def test_missing_anchor_falls_back(self):
        r=graph_retrieve("error",self.docs,self.graph,"unknown",10,10,self.embed,k=2)
        self.assertEqual([x["id"] for x in r],["a","b"])
        self.assertTrue(all(x["distance"] is None for x in r))

