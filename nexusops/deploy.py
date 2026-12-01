"""Single-command private NexusOps deployment. No paid APIs, admin, or public listeners."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
from contextlib import closing
import subprocess
import sys
import tempfile
import time
import zipfile
from http.cookiejar import CookieJar
from urllib.request import Request,build_opener,ProxyHandler,HTTPCookieProcessor
from urllib.error import HTTPError
from .portable_models import ARTIFACTS,digest,download

def assert_ports(ports):
    if len(set(ports))!=len(ports) or any(not 1024<=p<=65535 for p in ports):
        raise ValueError("Use distinct ports between 1024 and 65535")
    sockets=[]
    try:
        for p in ports:
            sock=socket.socket();sockets.append(sock)
            # Windows exclusive address use prevents accidentally sharing a port.
            if hasattr(socket,"SO_EXCLUSIVEADDRUSE"):
                sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            try:sock.bind(("127.0.0.1",p))
            except OSError as exc:raise RuntimeError(f"Port {p} is already occupied; choose another port or stop your previous NexusOps instance") from exc
    finally:
        for sock in sockets:sock.close()

def runtime(models,prepare):
    if os.name!="nt":raise RuntimeError("This launcher is validated for Windows x64")
    missing=[name for name,_,size,sha in ARTIFACTS if not (models/name).is_file() or (models/name).stat().st_size!=size or digest(models/name)!=sha]
    if missing:
        if not prepare:raise RuntimeError("Missing or invalid artifacts; launch with --prepare")
        download(models)
    root=models/"runtime"
    if not (root/"llama-server.exe").is_file():
        if not prepare:raise RuntimeError("Missing runtime; launch with --prepare")
        download(models)
    def verify_runtime():
        with zipfile.ZipFile(models/"llama-cpu.zip") as z:
            for item in z.infolist():
                if item.is_dir():continue
                dest=(root/item.filename).resolve()
                if not dest.is_relative_to(root.resolve()):
                    raise ValueError("Unsafe runtime archive member")
                if not dest.is_file():
                    raise RuntimeError("Runtime missing a verified archive member")
                with z.open(item) as f:expected=hashlib.file_digest(f,"sha256").hexdigest()
                if digest(dest)!=expected:raise RuntimeError("Runtime member checksum mismatch: "+item.filename)
    try:
        verify_runtime()
    except RuntimeError:
        if not prepare:raise
        print("Repairing extracted runtime from verified archive",flush=True)
        download(models)
        verify_runtime()
    exe=root/"llama-server.exe"
    check=subprocess.run([str(exe),"--version"],cwd=root,capture_output=True,timeout=30)
    if check.returncode:raise RuntimeError("llama.cpp runtime unavailable; install the official Visual C++ x64 Redistributable")
    return exe

class Stack:
    def __init__(self,state,env):
        self.state=state;self.env=env;self.children=[]
    def start(self,name,args,cwd=None):
        log=(self.state/(name+".log")).open("wb")
        try:
            proc=subprocess.Popen(args,cwd=cwd,env=self.env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        except BaseException:log.close();raise
        self.children.append((name,proc,log));return proc
    def check(self):
        for name,proc,_ in self.children:
            if proc.poll() is not None:raise RuntimeError(f"{name} exited ({proc.returncode}); see {self.state/name}.log")
    def close(self):
        for _,proc,_ in reversed(self.children):
            if proc.poll() is None:proc.terminate()
        for _,proc,log in reversed(self.children):
            try:proc.wait(timeout=8)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
            finally:log.close()

def request(port,path,body=None,token=None,opener=None,origin=False):
    base=f"http://127.0.0.1:{port}"
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    if origin:headers["Origin"]=base
    req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with (opener or build_opener(ProxyHandler({}))).open(req,timeout=240 if body is not None else 3) as r:return json.load(r)

def wait_ready(stack,port,path,token=None,timeout=180):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        stack.check()
        try:return request(port,path,token=token)
        except (OSError,ValueError):time.sleep(.5)
    raise RuntimeError(f"Readiness timed out on port {port}")

def denied(action,expected):
    try:action()
    except HTTPError as exc:
        if exc.code in expected:return
        raise
    raise RuntimeError("Unauthenticated request unexpectedly succeeded")

def smoke(a,key):
    # Real inference and auth in an isolated disposable deployment state.
    denied(lambda:request(a.embed_port,"/v1/embeddings",{"model":"nomic","input":["test"]}),{401,403})
    denied(lambda:request(a.chat_port,"/v1/chat/completions",{"model":"qwen","messages":[{"role":"user","content":"test"}],"max_tokens":1}),{401,403})
    denied(lambda:request(a.port,"/api/cases"),{401})
    browser=build_opener(ProxyHandler({}),HTTPCookieProcessor(CookieJar()))
    credentials={"email":"deploy-smoke@example.test","password":secrets.token_urlsafe(20)}
    request(a.port,"/api/auth/setup",credentials,opener=browser,origin=True)
    cases=request(a.port,"/api/cases",opener=browser)
    if not cases:raise RuntimeError("No benchmark cases")
    item=request(a.port,"/api/investigate-agentic",{"case_id":cases[0]},opener=browser,origin=True)
    findings=item["findings"]
    if findings["mode"]!="agentic" or findings["verification_transport"]!="a2a":raise RuntimeError("AI verification path missing")
    if item["id"] not in {r["id"] for r in request(a.port,"/api/incidents",opener=browser)}:raise RuntimeError("Missing stored result")
    request(a.port,"/api/auth/logout",{},opener=browser,origin=True)
    denied(lambda:request(a.port,"/api/cases",opener=browser),{401})
    print("DEPLOY_SMOKE_OK",json.dumps({"case":cases[0],"route":findings["route"],"diagnosis_status":findings["diagnosis"]["status"],"transport":"a2a","auth":"verified","model_keys":"verified","persistence":"verified"}),flush=True)

def backup_state(state):
    """Snapshot only the account and incident SQLite databases, not secrets."""
    state=Path(state).resolve()
    sources=[state/"auth.sqlite",state/"incidents.sqlite"]
    sources.extend(sorted((state/"incidents-accounts").glob("*.sqlite")))
    sources=[p for p in sources if p.is_file()]
    if not sources:raise ValueError("No local account or incident databases found")
    if any(p.is_symlink() or not p.resolve().is_relative_to(state) for p in sources):
        raise ValueError("Database outside backup scope")
    parent=state/"backups";parent.mkdir(parents=True,exist_ok=True)
    # Publish the backup only after each database passed integrity verification.
    with tempfile.TemporaryDirectory(prefix="staging-",dir=parent) as tmp:
        staging=Path(tmp)/"snapshot";staging.mkdir()
        for source in sources:
            dest=staging/source.relative_to(state);dest.parent.mkdir(parents=True,exist_ok=True)
            with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(dest)) as dst:
                src.backup(dst)
                if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise RuntimeError("Database backup integrity check failed")
        out=parent/(time.strftime("%Y%m%d-%H%M%S")+"-"+secrets.token_hex(4))
        staging.rename(out)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765);p.add_argument("--chat-port",type=int,default=8766);p.add_argument("--embed-port",type=int,default=8767);p.add_argument("--verifier-port",type=int,default=8771)
    p.add_argument("--root",type=Path,default=Path("data/dev/blind"));p.add_argument("--models",type=Path,default=Path("models"));p.add_argument("--state",type=Path,default=Path("runs"))
    p.add_argument("--prepare",action="store_true");p.add_argument("--smoke",action="store_true");p.add_argument("--backup",action="store_true",help="Back up local account and incident DBs and exit")
    a=p.parse_args()
    a.root=a.root.resolve();a.models=a.models.resolve();a.state=a.state.resolve()
    if a.backup:
        print("BACKUP_VERIFIED",backup_state(a.state),flush=True);return
    assert_ports([a.port,a.chat_port,a.embed_port,a.verifier_port])
    if not (a.root/"manifest.json").is_file():
        if not a.prepare or a.root!=Path("data/dev/blind").resolve():raise RuntimeError("Missing dataset manifest; prepare the default dataset or provide --root")
        from .benchmark import prepare
        prepare(a.root.parent)
    from .tool_store import TelemetryStore
    store=TelemetryStore(a.root)
    if not store.cases():raise RuntimeError("Dataset has no cases")
    for case in store.cases():
        if not (a.root/(case+".csv")).is_file():raise RuntimeError("Missing case: "+case)
    exe=runtime(a.models,a.prepare)
    a.state.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="nexusops-session-",dir=a.state) as tmp:
        session=Path(tmp);state=session if a.smoke else a.state
        key=secrets.token_urlsafe(32);keyfile=session/"model.key";keyfile.write_text(key,encoding="utf8")
        tokenfile=session/"verifier.token"
        env=dict(os.environ,NEXUSOPS_CHAT_PORT=str(a.chat_port),NEXUSOPS_EMBED_PORT=str(a.embed_port),NEXUSOPS_MODEL_KEY_FILE=str(keyfile),LANGSMITH_TRACING="false",LANGCHAIN_TRACING_V2="false",PYTHONUNBUFFERED="1")
        stack=Stack(a.state,env)
        try:
            for name,port,model,flags in [("deploy-chat",a.chat_port,"qwen.gguf",["-t","4","--alias","qwen"]),("deploy-embed",a.embed_port,"nomic.gguf",["-t","2","--alias","nomic","--embedding","--pooling","mean"])]:
                stack.start(name,[str(exe),"-m",str(a.models/model),"--host","127.0.0.1","--port",str(port),"--api-key-file",str(keyfile),"--no-webui","--no-webui-mcp-proxy","-c","4096","-np","1",*flags],cwd=exe.parent)
            wait_ready(stack,a.chat_port,"/health",key);wait_ready(stack,a.embed_port,"/health",key)
            print("MODEL_SERVICES_READY",flush=True)
            stack.start("deploy-verifier",[sys.executable,"-m","nexusops.a2a_verify","--port",str(a.verifier_port),"--token-file",str(tokenfile)])
            end=time.monotonic()+20
            while not tokenfile.is_file():
                stack.check()
                if time.monotonic()>end:raise RuntimeError("Verifier did not issue token")
                time.sleep(.1)
            wait_ready(stack,a.verifier_port,"/.well-known/agent-card.json",tokenfile.read_text().strip(),20)
            stack.start("deploy-dashboard",[sys.executable,"-m","nexusops.dashboard","--port",str(a.port),"--root",str(a.root),"--db",str(state/"incidents.sqlite"),"--auth-db",str(state/"auth.sqlite"),"--verifier-port",str(a.verifier_port),"--a2a-token-file",str(tokenfile)])
            wait_ready(stack,a.port,"/healthz",timeout=30)
            print(f"NEXUSOPS_READY http://127.0.0.1:{a.port}",flush=True)
            if a.smoke:smoke(a,key)
            else:
                print("Press Ctrl+C to stop all four owned services.",flush=True)
                while True:stack.check();time.sleep(1)
        except KeyboardInterrupt:pass
        finally:stack.close()
    print("NEXUSOPS_SERVICES_STOPPED",flush=True)
if __name__=="__main__":main()
