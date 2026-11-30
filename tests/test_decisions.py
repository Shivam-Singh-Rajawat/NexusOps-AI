import unittest
from nexusops.llamacpp import LlamaCpp
from nexusops.retrieval import validate_diagnosis

class DecisionTests(unittest.TestCase):
    def test_compact_decision_is_grounded(self):
        class Model(LlamaCpp):
            def _post(self,port,path,body):
                self.body=body
                return {"choices":[{"message":{"content":'{"evidence_id":"m1"}'}}]}
        model=Model()
        result=model.diagnose([{"id":"m1","service":"db","text":"db CPU rose from 1 to 9"}],["db"])
        self.assertEqual(result["status"],"hypothesis")
        self.assertEqual(result["service"],"db")
        self.assertEqual(result["evidence_ids"],["m1"])
        self.assertIn("db CPU rose",result["reason"])
        self.assertEqual(model.body["response_format"]["json_schema"]["schema"]["properties"]["evidence_id"]["enum"],["m1","abstain"])
    def test_malformed_output_abstains(self):
        class Model(LlamaCpp):
            def _post(self,*args):return {"choices":[{"message":{"content":'{"evidence_id":'}}]}
        self.assertEqual(Model().diagnose([{"id":"m1","service":"db","text":"CPU"}],["db"])["status"],"abstain")
    def test_cross_service_citation_rejected(self):
        answer={"status":"hypothesis","service":"db","reason":"shift","evidence_ids":["m1"]}
        self.assertEqual(validate_diagnosis(answer,[{"id":"m1","service":"web"}],["db","web"])["status"],"abstain")
