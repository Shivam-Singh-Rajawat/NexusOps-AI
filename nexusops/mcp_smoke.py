"""Exercise a real MCP stdio client/server session with isolated test data by default."""
import argparse
import asyncio
import sys
import tempfile
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main(root):
    params=StdioServerParameters(command=sys.executable,args=["-m","nexusops.mcp_server","--root",str(Path(root).resolve())])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            names={t.name for t in tools.tools}
            assert {"list_cases","rank_anomalies","get_case_evidence"}<=names,names
            cases=await session.call_tool("list_cases",{})
            assert not cases.isError,cases
            rank=await session.call_tool("rank_anomalies",{"case_id":"case-001","limit":3})
            assert not rank.isError,rank
            evidence=await session.call_tool("get_case_evidence",{"case_id":"case-001"})
            assert not evidence.isError,evidence
            bad=await session.call_tool("rank_anomalies",{"case_id":"../labels","limit":3})
            assert bad.isError,bad
            print("MCP stdio discovery, read-only calls and denied invalid case: PASS")

def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,help="Optional prepared benchmark directory containing case-001")
    args=parser.parse_args()
    if args.root is not None:
        asyncio.run(main(args.root))
    else:
        with tempfile.TemporaryDirectory(prefix="nexusops-mcp-smoke-") as directory:
            root=Path(directory)
            (root/"manifest.json").write_text('[{"id":"case-001","cutoff":6}]',encoding="utf-8")
            (root/"case-001.csv").write_text("time,db_cpu,web_cpu\n"+"\n".join(f"{i},{10 if i<6 else 90},20" for i in range(12))+"\n",encoding="utf-8")
            asyncio.run(main(root))

if __name__=="__main__":
    cli()
