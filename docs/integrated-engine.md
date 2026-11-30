# Integrated AI engine (backend milestone)

The application now exposes an authenticated POST /api/investigate-agentic endpoint with JSON {"case_id":"case-001"}. It invokes an actual MCP stdio subprocess, discovers and calls get_case_evidence, and passes authorized ranked metric evidence into LangGraph. The workflow uses TAGR's rule-based graph/hybrid route, local dense and BM25 retrieval, a structured model response and evidence-ID/service validation. Successful reports (including explicit abstentions) are persisted in the existing incident store; unavailable AI services return HTTP 503, not a fake diagnosis or silent statistical fallback. A single concurrent AI request is permitted. The existing frontend and statistical endpoint remain unchanged.

Local model launch (Windows, separate terminal):
    .venv\Scripts\python.exe -m nexusops.model_runtime

Then:
    .venv\Scripts\python.exe -m nexusops.engine case-001 --out runs/agentic-case-001.json
    .venv\Scripts\python.exe -m nexusops.agent_benchmark predict
    .venv\Scripts\python.exe -m nexusops.agent_benchmark score

The prediction stage reads only the blind case directory. Scoring is separate and counts abstentions/missing predictions as misses. Hit@3 for single-hypothesis output is equivalent to Hit@1; do not compare it with a ranked baseline's Hit@3 as though the methods return equal-length lists.

Optional --topology <file.json> on the engine or dashboard supplies explicitly observed dependency edges with source, target, valid_from, valid_to, observed_at. With no edges, retrieval correctly uses hybrid only. The existing ten RE1-OB cases contain metrics, not observed trace topology; no synthetic edges are presented as actual data.

Verification: controlled-model tests exercise real MCP subprocess, graph routing and HTTP persistence, including invalid case denial. All pinned model weights and runtime archive are checksum-verified. Windows executable failed with 0xC0000135 (missing DLL); the official Microsoft Visual C++ redistributable installation requires administrator approval. Real Qwen/Nomic inference, learned TAGR, trace-derived topology, independent A2A agents, sandbox remediation, and held-out research evaluation are not completed. No new accuracy score is claimed. No paid APIs or frontend redesign.
