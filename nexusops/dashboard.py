"""Loopback-only browser dashboard for real telemetry and durable investigations."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from .incident_store import IncidentStore
from .tool_store import TelemetryStore

def create_server(root,database,port=0):
    store=TelemetryStore(root)
    history=IncidentStore(database)
    html=Path(__file__).with_name("dashboard.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def _send(self,code,body,mime):
            self.send_response(code)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def _json(self,code,value):
            self._send(code,json.dumps(value,allow_nan=False).encode(),"application/json")
        def _local(self):
            if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
                self._json(403,{"error":"Invalid local host"})
                return False
            return True
        def do_GET(self):
            if not self._local():
                return
            path=urlsplit(self.path).path
            if path in {"/","/index.html","/dashboard","/dashboard/"}:
                self._send(200,html,"text/html; charset=utf-8")
            elif path=="/favicon.ico":
                self._send(204,b"","image/x-icon")
            elif path=="/api/cases":
                self._json(200,store.cases())
            elif path=="/api/telemetry":
                try:
                    ids=parse_qs(urlsplit(self.path).query).get("case_id",[])
                    if len(ids)!=1:
                        raise ValueError("Expected one case")
                    self._json(200,store.preview(ids[0]))
                except (ValueError,KeyError,TypeError):
                    self._json(400,{"error":"Invalid telemetry case"})
            elif path=="/api/incidents":
                self._json(200,history.recent())
            else:
                self._json(404,{"error":"Not found"})
        def do_POST(self):
            if not self._local():
                return
            if self.path!="/api/investigate":
                self._json(404,{"error":"Not found"}); return
            origin=self.headers.get("Origin")
            if origin and origin not in {f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"}:
                self._json(403,{"error":"Origin denied"}); return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if self.headers.get_content_type()!="application/json" or not 0<n<=2048:
                    raise ValueError("Expected bounded JSON")
                obj=json.loads(self.rfile.read(n))
                case=obj["case_id"]
                if not isinstance(case,str):
                    raise ValueError("Invalid case")
                metrics=store.rank(case,10)
                findings={"mode":"statistical","metrics":metrics,"status":"hypothesis" if any(m["score"]>0 for m in metrics) else "abstain"}
                ident=history.create(case,findings)
                self._json(200,history.get(ident))
            except (ValueError,TypeError,KeyError):
                self._json(400,{"error":"Invalid case or request"})
        def log_message(self,format,*args):
            pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--root",type=Path,default=Path("data/dev/blind"))
    p.add_argument("--db",type=Path,default=Path("runs/incidents.sqlite"))
    args=p.parse_args()
    with create_server(args.root,args.db,args.port) as server:
        print(f"NexusOps dashboard: http://127.0.0.1:{server.server_port}",flush=True)
        server.serve_forever()

if __name__=="__main__":
    main()
