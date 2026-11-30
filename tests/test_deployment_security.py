import json,os,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from nexusops.llamacpp import LlamaCpp
from nexusops.dashboard import create_server

class DeploymentSecurityTests(unittest.TestCase):
    def test_model_client_uses_configured_port_and_bearer(self):
        seen=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append(self.headers.get("Authorization"))
                self.rfile.read(int(self.headers["Content-Length"]))
                body=b'{"data":[{"index":0,"embedding":[1,2]}]}'
                self.send_response(200);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                key=Path(tmp)/"key";key.write_text("fixture-only-token")
                with patch.dict(os.environ,{"NEXUSOPS_EMBED_PORT":str(server.server_port),"NEXUSOPS_MODEL_KEY_FILE":str(key)}):
                    client=LlamaCpp()
                    self.assertEqual(client.embedding_port,server.server_port)
                    self.assertEqual(client.embed(["x"]),[[1,2]])
                self.assertEqual(seen,["Bearer fixture-only-token"])
        finally:server.shutdown();server.server_close();t.join()

    def test_health_is_minimal_and_rejects_forged_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]')
            server=create_server(root,root/"db.sqlite",0,auth_db=root/"auth.sqlite")
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base+"/healthz") as response:
                    self.assertEqual(json.load(response),{"status":"ok"})
                    self.assertEqual(response.headers["Referrer-Policy"],"no-referrer")
                for req,code in [(Request(base+"/healthz",headers={"Host":"evil.example"}),403),(Request(base+"/api/cases"),401)]:
                    with self.assertRaises(HTTPError) as e:urlopen(req)
                    self.assertEqual(e.exception.code,code)
            finally:server.shutdown();server.server_close();t.join()
