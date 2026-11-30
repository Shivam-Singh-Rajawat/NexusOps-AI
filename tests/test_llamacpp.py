import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from nexusops.llamacpp import LlamaCpp

class AdapterTests(unittest.TestCase):
    def test_local_http_requests_and_order(self):
        seen=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                obj=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append((self.path,obj))
                if self.path=="/v1/embeddings":
                    data={"data":[{"index":1,"embedding":[0,1]},{"index":0,"embedding":[1,0]}]}
                else:
                    data={"choices":[{"message":{"content":json.dumps({"status":"hypothesis","service":"db","reason":"shift","evidence_ids":["e1"]})}}]}
                body=json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            client=LlamaCpp(server.server_port,server.server_port)
            self.assertEqual(client.embed(["timeout","db error"]),[[1,0],[0,1]])
            self.assertEqual(seen[0][1]["input"],["search_query: timeout","search_document: db error"])
            self.assertEqual(client.diagnose([{"id":"e1","text":"shift"}],["db"])["service"],"db")
            self.assertEqual(seen[1][1]["response_format"]["type"],"json_schema")
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

