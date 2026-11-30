"""Local stdio MCP server: read-only telemetry tools."""
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .tool_store import TelemetryStore

def build_server(root):
    store=TelemetryStore(root)
    server=FastMCP("NexusOps-Telemetry")
    @server.tool()
    def list_cases() -> list[str]:
        """List authorized anonymous telemetry cases."""
        return store.cases()

    @server.tool()
    def rank_anomalies(case_id: str, limit: int=5) -> list[dict]:
        """Rank metric shifts for an authorized case. Scores are not probabilities."""
        return store.rank(case_id,limit)
    return server

if __name__=="__main__":
    build_server(Path("data/dev/blind")).run(transport="stdio")

