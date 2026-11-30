# Development log — v0.1 (2026-11-30)
- Python 3.12.10; virtual environment .venv; pyarrow 21.0.0.
- Zero additional paid services. Local CPU execution.
- Upstream: https://huggingface.co/datasets/phamquiluan/RCAEval ; revision 8b6c06a7a15bcecdbf70b611a13b789c5925dc17.
- Benchmark: 10 RE1-OB development cases (two distinct services per fault category); selected deterministically and shuffled before anonymizing. This is a small exploratory split, not a held-out or publication result.
- Oracle cutoff: upstream fault injection timestamp. No real-time detection claim.
- Inference receives numeric telemetry, anonymized IDs and cutoffs; scorer reads labels separately. Directory separation is not an OS-level sandbox. Future LLM agents must be prevented from reading the private label directory.
- Baseline: median shift divided by robust MAD-based scale (floor for constant metrics), max positive metric score per service.
- Actual result: Hit@1 1.0, Hit@3 1.0, MRR 1.0, n=10. Do not generalize.
- Original sample: https://github.com/phamquiluan/baro/releases/download/0.0.4/simple_data.csv ; SHA256 3eb6169a63f86c5878c277434936e1f4bbbd7f30dcf7f87dc3496bea8cae7f1a. Parsed 57 metrics; no labeled score for that sample.
- Test history: initial baseline stubs failed 5 tests, implementation passed 5; adapter stubs failed 3 tests, implementation passed 3; combined suite 8 passed.
- Next: actual local model inference, hybrid retrieval and evidence-grounded response; then graph, agents, protocols, TAGR, safe sandbox, dashboard and larger locked evaluation.


## v0.2 development update
Implemented BM25+dense reciprocal-rank fusion, evidence time filtering, citation-ID and service validation, loopback Ollama adapter, read-only telemetry store, in-memory temporal graph, graph-aware retrieval heuristic, MCP server and bounded LangGraph workflow. Unit tests use controlled embeddings/model outputs where appropriate; live model and MCP tests need the dependency and model installations. Citation existence checking is not entailment or causal verification. The graph test uses synthetic topology, not RCAEval trace-derived topology. The heuristic is not a trained TAGR module. No cloud inference or paid API.
Local setup: scripts/continue-local.ps1 ; transcript: runs/local-setup.log. Ollama installer HEAD request returned HTTP 200, content length 1953925384 bytes. Installation was not yet verified when this entry was written. A 20-minute bounded wait for each install is used; if it times out, rerun after the installer completes. The setup script performs tests, MCP protocol smoke test, and local model downloads before attempting the real sample diagnosis.


## Dashboard and portable-model update
- Added SQLite incident history, rule-based TAGR graph-versus-hybrid routing, and local read-only dashboard at 127.0.0.1:8765.
- Actual dashboard API processed case-001 from RCAEval and saved one local record. Leading statistical hypothesis: cartservice. This is not new generalization evidence.
- 24 tests passed, including real HTTP dashboard and persistence tests; MCP stdio integration passed. Added one adapter protocol-fixture test (tested after implementation, not a red-green cycle).
- Initial public GitHub push succeeded after moving the CI workflow to a docs template because OAuth lacks workflow scope.
- Stalled Ollama installer was stopped; pinned portable CPU runtime and model downloads launched. Live model smoke test not yet verified.

