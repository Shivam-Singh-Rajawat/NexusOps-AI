"""MCP-backed incident engine: actual tool calls, bounded retrieval and verification."""
import argparse
import hashlib
import asyncio
import json
import os
from pathlib import Path
import sys
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from .workflow import build_workflow
from .llamacpp import LlamaCpp
from .temporal_graph import TemporalGraph

async def read_evidence(root,case_id):
    params=StdioServerParameters(command=sys.executable,args=["-m","nexusops.mcp_server","--root",str(Path(root).resolve())])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            if "get_case_evidence" not in {t.name for t in tools.tools}:raise RuntimeError("Required MCP tool unavailable")
            result=await session.call_tool("get_case_evidence",{"case_id":case_id})
    if result.isError:raise ValueError("MCP rejected case or evidence unavailable")
    data=result.structuredContent
    if not isinstance(data,dict):
        texts=[c.text for c in result.content if c.type=="text"]
        if len(texts)!=1:raise RuntimeError("Missing MCP evidence")
        data=json.loads(texts[0])
    if not isinstance(data,dict) or not {"ranks","cutoff","observed_at"}<=data.keys():raise RuntimeError("Invalid MCP evidence")
    return data

def investigate_case(root,case_id,client=None,graph=None,verifier=None,router=None,history=None):
    os.environ["LANGSMITH_TRACING"]="false"
    os.environ["LANGCHAIN_TRACING_V2"]="false"
    client=client if client is not None else LlamaCpp()
    state=asyncio.run(read_evidence(root,case_id))
    # Read graph only after MCP has authorized the case identifier.
    graph_file=Path(root)/(case_id+".graph.json")
    if graph is None and graph_file.is_file():
        graph=TemporalGraph(json.loads(graph_file.read_text(encoding="utf8")))
    result=build_workflow(client,graph=graph,verifier=verifier,router=router).invoke(state)
    fingerprint=None;context=[]
    if history is not None:
        from .memory import reviewed_context
        h=hashlib.sha256()
        for file in (Path(root)/(case_id+".csv"),graph_file):
            if file.is_file():h.update(hashlib.sha256(file.read_bytes()).digest())
        h.update(json.dumps({"cutoff":state["cutoff"],"topology":graph.edges if graph else []},sort_keys=True).encode())
        fingerprint=h.hexdigest()
        context=reviewed_context(history,case_id,fingerprint," ".join(r["text"] for r in result.get("selected",[])),client.embed)
    return {"mode":"agentic","dataset_fingerprint":fingerprint,"reviewed_context":context,"metrics":state["ranks"][:10],"diagnosis":result["diagnosis"],
            "status":result["diagnosis"]["status"],"route":result["route"],"route_reason":result.get("route_reason","No positive anomaly evidence"),
            "evidence":result.get("selected",[]),"trace":result["trace"],"tools":["get_case_evidence"],
            "verification_transport":"a2a" if verifier is not None else "in-process","model":client.model,"embedding_model":client.embedding_model,
            "cutoff":state["cutoff"],"observed_at":state["observed_at"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case_id");p.add_argument("--root",type=Path,default=Path("data/dev/blind"))
    p.add_argument("--topology",type=Path,help="Explicit observed service dependency edges in JSON")
    p.add_argument("--out",type=Path)
    p.add_argument("--a2a-token-file",type=Path,help="Use separate loopback verification agent on port 8771")
    p.add_argument("--router",type=Path,help="Pilot router model report")
    args=p.parse_args()
    os.environ["LANGSMITH_TRACING"]="false";os.environ["LANGCHAIN_TRACING_V2"]="false"
    graph=TemporalGraph(json.loads(args.topology.read_text(encoding="utf-8"))) if args.topology else None
    verifier=None
    if args.a2a_token_file:
        from .a2a_verify import A2AVerifier
        verifier=A2AVerifier(8771,args.a2a_token_file.read_text(encoding="utf8").strip())
    result=investigate_case(args.root,args.case_id,graph=graph,verifier=verifier,router=json.loads(args.router.read_text(encoding="utf8"))["model"] if args.router else None)
    output=json.dumps(result,indent=2,allow_nan=False)
    if args.out:args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(output+"\n",encoding="utf-8")
    print(output)
if __name__=="__main__":main()
