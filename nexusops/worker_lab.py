"""Disposable loopback service recovery lab; never targets external processes."""
import argparse,json,subprocess,sys,tempfile,time,secrets
from pathlib import Path
from urllib.request import Request,urlopen,ProxyHandler,build_opener
from urllib.error import HTTPError

WORKER = """
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import sys,hmac,json
ready,token,health=sys.argv[1:]
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!="/health" or not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):
            self.send_response(403);self.end_headers();return
        data=json.dumps({"healthy":health=="healthy"}).encode()
        self.send_response(200 if health=="healthy" else 503)
        self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(data)))
        self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
with HTTPServer(("127.0.0.1",0),H) as server:
    Path(ready).write_text(str(server.server_port))
    server.serve_forever()
"""

def recover_worker(*,approved=False,persistent_fault=False):
    workers=[]
    audit=[]
    token=secrets.token_urlsafe(32)
    def stop(proc):
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
    def start(root,healthy):
        ready=root/f"ready-{len(workers)}"
        proc=subprocess.Popen([sys.executable,"-I","-c",WORKER,str(ready),token,"healthy" if healthy else "fault"],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        workers.append(proc)
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if proc.poll() is not None:raise RuntimeError("Worker failed to start")
            if ready.exists():
                try:
                    port=int(ready.read_text())
                    if 1<=port<=65535:return proc,port
                except (OSError,ValueError):pass
            time.sleep(.025)
        raise RuntimeError("Worker startup timed out")
    def health(worker):
        proc,port=worker
        req=Request(f"http://127.0.0.1:{port}/health",headers={"Authorization":"Bearer "+token})
        opener=build_opener(ProxyHandler({}))
        try:
            with opener.open(req,timeout=2) as r:status=r.status;data=json.load(r)
        except HTTPError as e:
            with e:status=e.code;data=json.load(e)
        return {"pid":proc.pid,"http_status":status,"healthy":bool(data["healthy"])}
    with tempfile.TemporaryDirectory(prefix="nexusops-lab-") as tmp:
        root=Path(tmp)
        try:
            old=start(root,False);before=health(old)
            audit.append("precheck: disposable service returned HTTP "+str(before["http_status"]))
            if not approved:
                status="approval_required";after=dict(before)
            else:
                audit.append("approval: disposable worker replacement only")
                replacement=start(root,not persistent_fault)
                candidate=health(replacement)
                audit.append("postcheck: replacement returned HTTP "+str(candidate["http_status"]))
                if candidate["healthy"] and candidate["http_status"]==200:
                    stop(old[0]);status="recovered";after=candidate
                    audit.append("commit: switched to healthy replacement")
                else:
                    stop(replacement[0]);status="rolled_back";after=health(old)
                    audit.append("rollback: retained original worker")
        finally:
            for proc in reversed(workers):stop(proc)
    return {"mode":"local_worker","status":status,"before":before,"after":after,"audit":audit,"cleaned_up":all(p.poll() is not None for p in workers)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--approve-worker",action="store_true");p.add_argument("--persistent-fault",action="store_true")
    a=p.parse_args();print(json.dumps(recover_worker(approved=a.approve_worker,persistent_fault=a.persistent_fault),indent=2))
if __name__=="__main__":main()
