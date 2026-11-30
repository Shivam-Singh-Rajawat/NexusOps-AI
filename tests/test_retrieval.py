import unittest
from nexusops.retrieval import hybrid_search, validate_diagnosis

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.docs=[{"id":"d1","text":"database timeout connection pool","observed_at":1},
                   {"id":"d2","text":"frontend css styling","observed_at":1},
                   {"id":"d3","text":"database timeout exact answer","observed_at":20}]
        self.embed=lambda texts: [[1.,0.] if "database" in t else [0.,1.] for t in texts]
    def test_hybrid_ranking_and_time_filter(self):
        rows=hybrid_search("database timeout",self.docs,self.embed,k=2,as_of=10)
        self.assertEqual([r["id"] for r in rows],["d1","d2"])
        self.assertGreater(rows[0]["score"],rows[1]["score"])
    def test_citation_validation(self):
        answer={"status":"hypothesis","service":"db","evidence_ids":["d1"],"reason":"Timeout observed"}
        self.assertEqual(validate_diagnosis(answer,self.docs[:1],["db"])["status"],"hypothesis")
        answer["evidence_ids"]=["fake"]
        self.assertEqual(validate_diagnosis(answer,self.docs[:1],["db"])["status"],"abstain")
    def test_unknown_service_and_no_evidence_abstain(self):
        answer={"status":"hypothesis","service":"unknown","evidence_ids":["d1"],"reason":"guess"}
        self.assertEqual(validate_diagnosis(answer,self.docs[:1],["db"])["status"],"abstain")
        self.assertEqual(validate_diagnosis({},[],["db"])["status"],"abstain")

