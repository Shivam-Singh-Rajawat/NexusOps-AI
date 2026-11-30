import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from nexusops.dashboard import create_server

class DashboardTests(unittest.TestCase):
    def test_real_http_investigation_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"manifest.json").write_text(json.dumps([{"id":"case-001","cutoff":6}]))
            (root/"case-001.csv").write_text("time,db_cpu,web_cpu\n"+"\n".join(f"{i},{10 if i<6 else 90},20" for i in range(12)))
            server=create_server(root,root/"incidents.sqlite",0)
            self.assertIsNotNone(server)
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base+"/") as r:
                    self.assertIn(b"NexusOps",r.read())
                for path in ("/?source=chat","/index.html","/dashboard/","/dashboard"):
                    try:
                        with urlopen(base+path) as r:
                            self.assertIn(b"NexusOps",r.read())
                    except HTTPError as e:
                        self.fail(f"{path} returned HTTP {e.code}")
                with urlopen(base+"/favicon.ico") as r:
                    self.assertEqual(r.status,204)
                with urlopen(base+"/api/cases") as r:
                    self.assertEqual(json.load(r),["case-001"])
                with urlopen(base+"/api/telemetry?case_id=case-001") as r:
                    preview=json.load(r)
                    self.assertEqual(preview["cutoff"],6)
                    self.assertEqual(preview["series"][0]["metric"],"db_cpu")
                    self.assertEqual(preview["series"][0]["points"][0],[0.0,10.0])
                    self.assertEqual(preview["series"][0]["points"][-1],[11.0,90.0])
                with self.assertRaises(HTTPError) as error:
                    urlopen(base+"/api/telemetry?case_id=../labels")
                self.assertEqual(error.exception.code,400)
                def post(case):
                    return urlopen(Request(base+"/api/investigate",data=json.dumps({"case_id":case}).encode(),headers={"Content-Type":"application/json"}))
                with post("case-001") as r:
                    result=json.load(r)
                    self.assertEqual(result["findings"]["metrics"][0]["service"],"db")
                    self.assertEqual(result["findings"]["mode"],"statistical")
                with urlopen(base+"/api/incidents") as r:
                    self.assertEqual(json.load(r)[0]["id"],result["id"])
                with self.assertRaises(HTTPError) as error:
                    post("../labels")
                self.assertEqual(error.exception.code,400)
            finally:
                server.shutdown()
                server.server_close()
                worker.join()
