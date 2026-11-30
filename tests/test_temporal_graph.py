import unittest
from nexusops.temporal_graph import TemporalGraph

class GraphTests(unittest.TestCase):
    def test_time_and_observation_boundaries(self):
        g=TemporalGraph([
          {"source":"checkout","target":"payment","valid_from":0,"valid_to":20,"observed_at":0},
          {"source":"payment","target":"db","valid_from":5,"valid_to":None,"observed_at":12},
          {"source":"checkout","target":"old","valid_from":0,"valid_to":5,"observed_at":0}])
        self.assertEqual(g.neighbors("checkout",10,10,2),{"payment":1})
        self.assertEqual(g.neighbors("checkout",10,15,2),{"payment":1,"db":2})
        self.assertEqual(g.neighbors("checkout",20,25,2),{})
    def test_cycle_and_hop_bound(self):
        g=TemporalGraph([{"source":a,"target":b,"valid_from":0,"valid_to":None,"observed_at":0}
                         for a,b in [("a","b"),("b","a"),("b","c"),("c","d")]])
        self.assertEqual(g.neighbors("a",1,1,2),{"b":1,"c":2})
    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            TemporalGraph([{"source":"a","target":"b","valid_from":4,"valid_to":2,"observed_at":0}])

