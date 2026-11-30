import tempfile, unittest, json, threading
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from nexusops.dashboard import create_server
from pathlib import Path
from nexusops.engine import investigate_case

class Model:
    model="fixture"
    embedding_model="fixture"
    def embed(self,texts): return [[1.,0.] for _ in texts]
    def diagnose(self,evidence,services):
        return {"status":"hypothesis","service":"db","reason":"shift","evidence_ids":[evidence[0]["id"]]}

class EngineTests(unittest.TestCase):
    def test_actual_mcp_to_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text(json.dumps([{"id":"case-001","cutoff":6}]))
            (root/"case-001.csv").write_text("time,db_cpu,web_cpu\n"+"\n".join(f"{i},{10 if i<6 else 90},20" for i in range(12)))
            result=investigate_case(root,"case-001",Model())
            self.assertEqual(result["mode"],"agentic")
            self.assertEqual(result["diagnosis"]["service"],"db")
            self.assertEqual(result["route"],"hybrid")
            self.assertEqual(result["tools"],["get_case_evidence"])
            self.assertEqual(result["metrics"][0]["service"],"db")
            with self.assertRaises(ValueError):
                investigate_case(root,"../labels",Model())

    def test_agentic_http_saves_only_successful_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            (root/"case-001.csv").write_text("time,db_cpu\n"+"\n".join(f"{i},{10 if i<6 else 90}" for i in range(12)))
            server=create_server(root,root/"history.sqlite",0,agent_client=Model())
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def run(case):
                return urlopen(Request(base+"/api/investigate-agentic",data=json.dumps({"case_id":case}).encode(),headers={"Content-Type":"application/json","Origin":base}))
            try:
                result=json.load(run("case-001"))
                self.assertEqual(result["findings"]["diagnosis"]["service"],"db")
                self.assertEqual(result["findings"]["mode"],"agentic")
                with self.assertRaises(HTTPError) as error:run("../labels")
                self.assertEqual(error.exception.code,400)
                self.assertEqual(len(json.load(urlopen(base+"/api/incidents"))),1)
            finally:
                server.shutdown();server.server_close();t.join()
