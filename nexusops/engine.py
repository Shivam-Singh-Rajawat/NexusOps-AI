"""MCP-backed incident engine: actual tool calls, bounded retrieval and verification."""
import argparse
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

def investigate_case(root,case_id,client=None,graph=None):
    os.environ["LANGSMITH_TRACING"]="false"
    os.environ["LANGCHAIN_TRACING_V2"]="false"
    client=client if client is not None else LlamaCpp()
    state=asyncio.run(read_evidence(root,case_id))
    result=build_workflow(client,graph=graph).invoke(state)
    return {"mode":"agentic","metrics":state["ranks"][:10],"diagnosis":result["diagnosis"],
            "status":result["diagnosis"]["status"],"route":result["route"],"route_reason":result.get("route_reason","No positive anomaly evidence"),
            "evidence":result.get("selected",[]),"trace":result["trace"],"tools":["get_case_evidence"],
            "model":client.model,"embedding_model":client.embedding_model,
            "cutoff":state["cutoff"],"observed_at":state["observed_at"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case_id");p.add_argument("--root",type=Path,default=Path("data/dev/blind"))
    p.add_argument("--topology",type=Path,help="Explicit observed service dependency edges in JSON")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    os.environ["LANGSMITH_TRACING"]="false";os.environ["LANGCHAIN_TRACING_V2"]="false"
    graph=TemporalGraph(json.loads(args.topology.read_text(encoding="utf-8"))) if args.topology else None
    result=investigate_case(args.root,args.case_id,graph=graph)
    output=json.dumps(result,indent=2,allow_nan=False)
    if args.out:args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(output+"\n",encoding="utf-8")
    print(output)
if __name__=="__main__":main()
