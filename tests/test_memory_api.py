import tempfile,unittest,json,threading
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from nexusops.dashboard import create_server

class Model:
    model="fixture"
    embedding_model="fixture"
    def embed(self,texts):return [[1.,0.] for _ in texts]
    def diagnose(self,evidence,services):return {"status":"hypothesis","service":"db","reason":"shift","evidence_ids":[evidence[0]["id"]]}

class MemoryAPITests(unittest.TestCase):
    def test_reviewed_context_separate_from_live_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            case=root/"case-001.csv";case.write_text("time,db_cpu\n"+"\n".join(f"{i},{10 if i<6 else 90}" for i in range(12)))
            server=create_server(root,root/"history.sqlite",0,agent_client=Model())
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def post(path,obj):return json.load(urlopen(Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json","Origin":base})))
            def run():return post("/api/investigate-agentic",{"case_id":"case-001"})
            try:
                first=run()
                self.assertEqual(first["findings"].get("reviewed_context"),[])
                post("/api/incidents/review",{"incident_id":first["id"],"decision":"accepted","note":"Observed shift confirmed"})
                second=run()
                self.assertEqual(second["findings"]["reviewed_context"][0]["incident_id"],first["id"])
                self.assertNotIn(first["id"],second["findings"]["diagnosis"]["evidence_ids"])
                post("/api/incidents/review",{"incident_id":first["id"],"decision":"rejected","note":"Withdrawn"})
                self.assertEqual(run()["findings"]["reviewed_context"],[])
                post("/api/incidents/review",{"incident_id":first["id"],"decision":"accepted","note":"Earlier dataset only"})
                case.write_text(case.read_text().replace(",90",",91"))
                self.assertEqual(run()["findings"]["reviewed_context"],[])
                with self.assertRaises(HTTPError) as e:post("/api/incidents/review",{"incident_id":"invalid","decision":"accepted","note":"bad"})
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();server.server_close();thread.join()
