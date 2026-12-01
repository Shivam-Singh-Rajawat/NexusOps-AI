"""Loopback-only browser dashboard for real telemetry and durable investigations."""
import argparse
import json
import threading
import logging
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from .incident_store import IncidentStore
from .tool_store import TelemetryStore
from .auth import LocalAuth
from .google_auth import GoogleAuth

def create_server(root,database,port=0,auth_db=None,agent_client=None,topology=None,verifier=None,router=None,google=None):
    agent_lock=threading.Lock()
    auth=LocalAuth(auth_db) if auth_db is not None else None
    login_html=Path(__file__).with_name("login.html").read_bytes() if auth else b""
    store=TelemetryStore(root)
    history=IncidentStore(database)
    html=Path(__file__).with_name("dashboard.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def _history(self):
            account=auth.identity(self.headers.get("Cookie")) if auth else "owner"
            if account=="owner":return history
            if account is None:raise ValueError("Sign in required")
            return IncidentStore(Path(database).parent/(Path(database).stem+"-accounts")/(account+".sqlite"))
        def _redirect(self,url,cookies=()):
            self.send_response(303)
            self.send_header("Location",url)
            self.send_header("Cache-Control","no-store")
            self.send_header("Referrer-Policy","no-referrer")
            for cookie in cookies:self.send_header("Set-Cookie",cookie)
            self.send_header("Content-Length","0")
            self.end_headers()
        def _google(self,path):
            if not auth or not google:
                self._json(503,{"error":"Google sign-in is not configured"});return
            redirect="http://"+self.headers["Host"]+"/api/auth/google/callback"
            try:
                if path.endswith("/start"):
                    url,browser=google.begin(redirect)
                    self._redirect(url,["nexusops_oauth="+browser+"; Path=/api/auth/google; HttpOnly; SameSite=Lax; Max-Age=300"]);return
                params=parse_qs(urlsplit(self.path).query)
                sub,email=google.finish(params["state"][0],auth.token(self.headers.get("Cookie"),"nexusops_oauth"),params["code"][0],redirect)
                account=auth.google_account(sub,email)
                auth.revoke(self.headers.get("Cookie"))
                token=auth.issue(account)
                self._redirect("/",["nexusops_session="+token+"; Path=/; HttpOnly; SameSite=Lax; Max-Age=28800","nexusops_oauth=; Path=/api/auth/google; HttpOnly; SameSite=Lax; Max-Age=0"])
            except Exception:
                self._redirect("/login?google_error=1",["nexusops_oauth=; Path=/api/auth/google; HttpOnly; SameSite=Lax; Max-Age=0"])

        def _send(self,code,body,mime,cookie=None):
            self.send_response(code)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            if cookie: self.send_header("Set-Cookie",cookie)
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def _json(self,code,value,cookie=None):
            self._send(code,json.dumps(value,allow_nan=False).encode(),"application/json",cookie)
        def _local(self):
            if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
                self._json(403,{"error":"Invalid local host"})
                return False
            return True
        def _signed_in(self):
            return auth is None or auth.valid(self.headers.get("Cookie"))
        def _origin(self):
            return self.headers.get("Origin") in {f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"}
        def _auth_post(self,path):
            if not auth:
                self._json(404,{"error":"Authentication disabled in demo mode"});return
            if not self._origin():
                self._json(403,{"error":"Origin denied"});return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if self.headers.get_content_type()!="application/json" or not 0<n<=2048:
                    raise ValueError("Expected bounded JSON")
                obj=json.loads(self.rfile.read(n))
                if not isinstance(obj,dict): raise ValueError("Invalid request")
                if path=="/api/auth/logout":
                    auth.revoke(self.headers.get("Cookie"))
                    self._json(200,{"ok":True},"nexusops_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0");return
                email,password=obj.get("email"),obj.get("password")
                if path=="/api/auth/setup":
                    if not auth.setup(email,password):
                        self._json(409,{"error":"Workspace owner already exists"});return
                    account="owner"
                elif path=="/api/auth/signup":
                    account=auth.signup(email,password)
                    if account is None:
                        self._json(409,{"error":"This email already has a local account. Sign in instead."});return
                elif path=="/api/auth/login":
                    code,account=auth.authenticate(email,password)
                    if code!=200:
                        self._json(code,{"error":"Try again in a minute" if code==429 else "Email or password is incorrect"});return
                else:
                    self._json(404,{"error":"Not found"});return
                auth.revoke(self.headers.get("Cookie"))
                token=auth.issue(account)
                self._json(200,{"ok":True},f"nexusops_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800")
            except (ValueError,TypeError):
                self._json(400,{"error":"Invalid credentials or request. Use at least 12 password characters."})
        def do_GET(self):
            if not self._local():
                return
            path=urlsplit(self.path).path
            if path in {"/","/index.html","/dashboard","/dashboard/"}:
                self._send(200,html if self._signed_in() else login_html,"text/html; charset=utf-8")
            elif path=="/healthz":
                self._json(200,{"status":"ok"})
            elif path=="/favicon.ico":
                self._send(204,b"","image/x-icon")
            elif path in {"/login","/signup"}:
                self._send(200,login_html if auth and not self._signed_in() else html,"text/html; charset=utf-8")
            elif path in {"/api/auth/google/start","/api/auth/google/callback"}:
                self._google(path)
            elif path=="/api/auth/status":
                self._json(200,{"enabled":auth is not None,"setup":bool(auth and not auth.owner()),"signed_in":self._signed_in(),"google_enabled":google is not None})
            elif path.startswith("/api/") and not self._signed_in():
                self._json(401,{"error":"Sign in required"})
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
                except OSError:
                    self._json(503,{"error":"Telemetry file unavailable"})
            elif path=="/api/incidents":
                try:self._json(200,self._history().recent())
                except (OSError,sqlite3.Error):self._json(503,{"error":"Incident history unavailable"})
                except ValueError:self._json(401,{"error":"Sign in required"})
            else:
                self._json(404,{"error":"Not found"})
        def do_POST(self):
            if not self._local():
                return
            if self.path.startswith("/api/auth/"):
                self._auth_post(self.path);return
            if not self._signed_in():
                self._json(401,{"error":"Sign in required"});return
            if auth and not self._origin():
                self._json(403,{"error":"Origin denied"});return
            if self.path not in {"/api/investigate","/api/investigate-agentic","/api/incidents/review"}:
                self._json(404,{"error":"Not found"}); return
            origin=self.headers.get("Origin")
            if origin and origin not in {f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"}:
                self._json(403,{"error":"Origin denied"}); return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if self.headers.get_content_type()!="application/json" or not 0<n<=2048:
                    raise ValueError("Expected bounded JSON")
                obj=json.loads(self.rfile.read(n))
                if not isinstance(obj,dict):raise ValueError("Expected JSON object")
                history=self._history()
                if self.path=="/api/incidents/review":
                    history.review(obj["incident_id"],obj["decision"],obj["note"])
                    self._json(200,{"ok":True});return
                case=obj["case_id"]
                if not isinstance(case,str) or case not in store.manifest:
                    raise ValueError("Invalid case")
                if self.path=="/api/investigate-agentic":
                    if not agent_lock.acquire(blocking=False):
                        self._json(429,{"error":"Another AI investigation is running"});return
                    try:
                        from .engine import investigate_case
                        findings=investigate_case(root,case,client=agent_client,graph=topology,verifier=verifier,router=router,history=history)
                    except Exception:
                        logging.exception("Agentic investigation failed")
                        self._json(503,{"error":"Local AI engine unavailable; check model services"});return
                    finally:
                        agent_lock.release()
                else:
                    metrics=store.rank(case,10)
                    findings={"mode":"statistical","metrics":metrics,"status":"hypothesis" if any(m["score"]>0 for m in metrics) else "abstain"}
                ident=history.create(case,findings)
                self._json(200,history.get(ident))
            except (ValueError,TypeError,KeyError):
                self._json(400,{"error":"Invalid case or request"})
            except (OSError,sqlite3.Error):
                self._json(503,{"error":"Local telemetry or incident storage unavailable"})
        def log_message(self,format,*args):
            pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--root",type=Path,default=Path("data/dev/blind"))
    p.add_argument("--db",type=Path,default=Path("runs/incidents.sqlite"))
    p.add_argument("--demo",action="store_true",help="Disable login for isolated local demo/testing")
    p.add_argument("--auth-db",type=Path,default=Path("runs/auth.sqlite"))
    p.add_argument("--topology",type=Path,help="Explicit observed service dependency edges in JSON")
    p.add_argument("--a2a-token-file",type=Path)
    p.add_argument("--verifier-port",type=int,default=8771)
    p.add_argument("--router",type=Path)
    args=p.parse_args()
    verifier=None
    if args.a2a_token_file:
        from .a2a_verify import A2AVerifier
        verifier=A2AVerifier(args.verifier_port,args.a2a_token_file.read_text(encoding="utf8").strip())
    router=json.loads(args.router.read_text(encoding="utf8"))["model"] if args.router else None
    from .temporal_graph import TemporalGraph
    topology=TemporalGraph(json.loads(args.topology.read_text(encoding="utf-8"))) if args.topology else None
    with create_server(args.root,args.db,args.port,auth_db=None if args.demo else args.auth_db,topology=topology,verifier=verifier,router=router,google=None if args.demo else GoogleAuth.load()) as server:
        print(f"NexusOps dashboard: http://127.0.0.1:{server.server_port}",flush=True)
        server.serve_forever()

if __name__=="__main__":
    main()
