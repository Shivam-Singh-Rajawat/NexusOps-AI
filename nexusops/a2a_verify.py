"""Local stateless A2A v0.3 JSON-RPC verifier (message/send subset only)."""
import argparse,hmac,json,os,secrets
from pathlib import Path
from uuid import uuid4
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
from .retrieval import validate_diagnosis

def create_verifier(port,token):
    if not token:raise ValueError("A local verifier token is required")
    class Handler(BaseHTTPRequestHandler):
        def send_json(self,code,obj):
            body=json.dumps(obj,allow_nan=False).encode()
            self.send_response(code);self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(body)))
            self.end_headers();self.wfile.write(body)
        def authorized(self):
            return not self.headers.get("Origin") and hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token)
        def do_GET(self):
            if not self.authorized():self.send_json(403,{"error":"Denied"});return
            if self.path!="/.well-known/agent-card.json":self.send_json(404,{"error":"Not found"});return
            self.send_json(200,{"name":"NexusOps evidence verifier","description":"Read-only evidence citation checks","url":f"http://127.0.0.1:{self.server.server_port}/","version":"0.1.0","protocolVersion":"0.3.0","preferredTransport":"JSONRPC","capabilities":{"streaming":False,"pushNotifications":False,"stateTransitionHistory":False},"defaultInputModes":["application/json"],"defaultOutputModes":["application/json"],"securitySchemes":{"localBearer":{"type":"http","scheme":"bearer"}},"security":[{"localBearer":[]}],"skills":[{"id":"verify","name":"Verify evidence","description":"Validate cited IDs and service","tags":["read-only","verification"]}]})
        def do_POST(self):
            if not self.authorized():self.send_json(403,{"error":"Denied"});return
            ident=None
            def error(code,message):self.send_json(200,{"jsonrpc":"2.0","id":ident,"error":{"code":code,"message":message}})
            try:
                n=int(self.headers.get("Content-Length","0"))
                if self.path!="/" or self.headers.get_content_type()!="application/json" or not 0<n<=65536:raise ValueError()
                obj=json.loads(self.rfile.read(n));ident=obj.get("id")
                if obj.get("jsonrpc")!="2.0" or not isinstance(ident,(str,int)):raise ValueError()
                if obj.get("method")!="message/send":error(-32601,"Method not found");return
                message=obj["params"]["message"]
                if message.get("role")!="user" or message.get("kind")!="message" or len(message["parts"])!=1 or message["parts"][0]["kind"]!="data":raise ValueError()
                payload=message["parts"][0]["data"]
                evidence,services=payload["evidence"],payload["services"]
                if not isinstance(evidence,list) or not isinstance(services,list) or len(evidence)>20 or len(services)>100:raise ValueError()
                result=validate_diagnosis(payload["answer"],evidence,services)
                self.send_json(200,{"jsonrpc":"2.0","id":ident,"result":{"kind":"message","role":"agent","messageId":uuid4().hex,"parts":[{"kind":"data","data":result}]}})
            except (ValueError,TypeError,KeyError,AttributeError,IndexError):error(-32602,"Invalid request parameters")
        def log_message(self,*args):pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

class A2AVerifier:
    def __init__(self,port,token):self.url=f"http://127.0.0.1:{port}";self.token=token
    def request(self,path,body=None):
        req=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        with urlopen(req,timeout=10) as r:return json.load(r)
    def __call__(self,answer,evidence,services):
        card=self.request("/.well-known/agent-card.json")
        if card["protocolVersion"]!="0.3.0" or card["url"]!=self.url+"/":raise RuntimeError("Unexpected verifier card")
        ident=uuid4().hex
        response=self.request("/",{"jsonrpc":"2.0","id":ident,"method":"message/send","params":{"message":{"kind":"message","role":"user","messageId":uuid4().hex,"parts":[{"kind":"data","data":{"answer":answer,"evidence":evidence,"services":services}}]}}})
        if response.get("id")!=ident or "error" in response:raise RuntimeError("Verifier RPC failed")
        msg=response["result"]
        if msg["role"]!="agent" or msg["kind"]!="message":raise RuntimeError("Invalid verifier response")
        return msg["parts"][0]["data"]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--port",type=int,default=8771);p.add_argument("--token-file",type=Path,default=Path("runs/a2a-verifier.token"));a=p.parse_args()
    a.token_file.parent.mkdir(parents=True,exist_ok=True)
    token=secrets.token_urlsafe(32)
    with create_verifier(a.port,token) as server:
        a.token_file.write_text(token,encoding="utf8")
        print("A2A verifier ready:",server.server_port,flush=True)
        try:server.serve_forever()
        finally:a.token_file.unlink(missing_ok=True)
