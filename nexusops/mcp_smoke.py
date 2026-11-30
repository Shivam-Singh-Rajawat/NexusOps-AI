"""Exercise a real MCP stdio client/server session."""
import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params=StdioServerParameters(command=sys.executable,args=["-m","nexusops.mcp_server"])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            names={t.name for t in tools.tools}
            assert {"list_cases","rank_anomalies"}<=names,names
            cases=await session.call_tool("list_cases",{})
            assert not cases.isError,cases
            rank=await session.call_tool("rank_anomalies",{"case_id":"case-001","limit":3})
            assert not rank.isError,rank
            bad=await session.call_tool("rank_anomalies",{"case_id":"../labels","limit":3})
            assert bad.isError,bad
            print("MCP stdio discovery, read-only call and denied invalid case: PASS")

if __name__=="__main__":
    asyncio.run(main())

