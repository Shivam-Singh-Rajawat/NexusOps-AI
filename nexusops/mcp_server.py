"""Local stdio MCP server: read-only telemetry tools."""
import argparse
import math
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .tool_store import TelemetryStore
from .baseline import rank_metrics

def build_server(root):
    store=TelemetryStore(root)
    server=FastMCP("NexusOps-Telemetry")
    @server.tool()
    def list_cases() -> list[str]:
        """List authorized anonymous telemetry cases."""
        return store.cases()
    @server.tool()
    def rank_anomalies(case_id:str,limit:int=5)->list[dict]:
        """Rank metric shifts for an authorized case. Scores are not probabilities."""
        return store.rank(case_id,limit)
    @server.tool()
    def get_case_evidence(case_id:str)->dict:
        """Return observed cutoff, observation horizon and ranked metric evidence."""
        rows=store._rows(case_id)
        cutoff=store.manifest[case_id]
        times=[]
        for row in rows:
            try:
                t=float(row["time"])
                if math.isfinite(t):times.append(t)
            except (ValueError,TypeError,KeyError):pass
        return {"cutoff":cutoff,"observed_at":max(times),"ranks":rank_metrics(rows,cutoff)[:20]}
    return server
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path("data/dev/blind"))
    build_server(parser.parse_args().root).run(transport="stdio")
