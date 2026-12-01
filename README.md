# NexusOps AI

**AI-powered incident intelligence and graph-guided root cause analysis for microservice systems.**

NexusOps AI turns operational telemetry into ranked fault hypotheses and evidence-linked incident investigations. It is a local-first, zero-API-cost research and engineering application designed for developers, SREs and AI researchers investigating distributed system failures.

## What NexusOps does

- Analyzes real service telemetry using robust median/MAD anomaly scoring.
- Ranks potentially faulty services and produces structured diagnostic reports.
- Combines BM25 and dense-vector retrieval using reciprocal rank fusion.
- Traverses time-valid service dependency graphs and ranks graph-relevant evidence.
- Orchestrates bounded investigations using LangGraph.
- Exposes read-only telemetry tools through a custom MCP stdio server.
- Checks evidence identifiers and service allowlists; abstains when required evidence is absent.
- Evaluates diagnostic predictions on anonymized RCAEval cases without providing labels to the ranking pipeline.

## Architecture

```mermaid
flowchart TD
    A[Incident telemetry] --> B[Anomaly detection]
    B --> C[Hybrid evidence retrieval]
    G[Temporal dependency graph] --> H[Graph-aware retrieval module]
    H --> C
    C --> D[Local LLM adapter]
    D --> E[Evidence validation]
    E --> F[Diagnostic report or abstention]
    M[Read-only MCP server] --> B
```

Graph-aware routing is integrated into the MCP-backed LangGraph workflow and tested with controlled model responses. Live local model inference has been verified; see the live AI milestone for measured accuracy.

## Quick start

Python 3.12 recommended. No paid API keys are needed.

```bash
git clone https://github.com/Shivam-Singh-Rajawat/NexusOps-AI.git
cd NexusOps-AI
python -m venv .venv
```

On Windows use `.venv/Scripts/python.exe`; on Linux/macOS use `.venv/bin/python` instead of `python` below.

```bash
python -m pip install -r requirements-benchmark.txt -r requirements-ai.txt
python -m unittest discover -s tests -v
python -m nexusops demo
```

The demo is synthetic. For real telemetry, prepare the pinned RCAEval development subset:

```bash
python -m nexusops.benchmark prepare
python -m nexusops.benchmark predict
python -m nexusops.benchmark score
python -m nexusops.mcp_smoke
```

Diagnose a CSV containing a numeric time column and service_metric headers:

```bash
python -m nexusops diagnose telemetry.csv --cutoff 1692569339 --out runs/prediction.json
```

The cutoff is the investigation reference timestamp, not an automatically detected fault time. Use a cutoff appropriate for your input.

## Research evaluation

| Metric | Initial development run |
| --- | ---: |
| Real RCAEval RE1-OB cases | 10 |
| Hit@1 | 100% |
| Hit@3 | 100% |
| Mean reciprocal rank | 1.000 |
| Automated tests | 49 passing |
| MCP protocol smoke test | Passed |

The development subset uses known fault-injection timestamps. These preliminary scores are not held-out generalization results. The statistical baseline does not establish causal proof. See [development log](docs/development-log.md) for methodology and limitations.

## Technology stack

Python · LangGraph · MCP · BM25 · dense-vector retrieval · temporal knowledge graphs · PyArrow · Ollama adapter · RCAEval

## Current release status

The CPU diagnostic CLI, benchmark pipeline, graph and retrieval modules, LangGraph workflow (tested with controlled model responses), and MCP telemetry tools are working. Live Qwen and Nomic inference have been verified; diagnostic reliability is still experimental.

Implemented: trace-derived topology, optional fitted TAGR router, operator-reviewed historical retrieval, synchronous A2A verifier and disposable worker recovery lab. Research limitations: the learned router underperforms graph retrieval, the small LLM underperforms the statistical baseline, and full A2A conformance and public production deployment are not verified.

NexusOps is a research prototype, not a production incident-response or autonomous repair system. It does not modify external infrastructure. No private telemetry, datasets, model weights or credentials are included in this repository.

## References

- RCAEval: https://github.com/phamquiluan/RCAEval
- Dataset: https://huggingface.co/datasets/phamquiluan/RCAEval
- AIOpsLab: https://github.com/microsoft/AIOpsLab
- Model Context Protocol: https://modelcontextprotocol.io/


## Local application dashboard

After preparing the benchmark cases, launch the local diagnostic workspace:

```bash
python -m nexusops.dashboard --port 8765
```

Open http://127.0.0.1:8765 in your browser. Select a real anonymized telemetry case, investigate it, inspect the anomaly rankings, and revisit saved incident records. SQLite stores the local investigation history in runs/incidents.sqlite. The web application is bound to loopback, not the public internet; it exposes no benchmark labels or remediation commands. The dashboard currently runs the statistical engine, independently of the optional LLM.

## Optional zero-cost CPU models

Windows users can use the portable llama.cpp backend rather than installing Ollama. It downloads a pinned CPU runtime, Qwen2.5-0.5B-Instruct Q4_K_M, and Nomic Embed Text v1.5 Q4_K_M into the ignored models/ directory, checking exact SHA-256 values before use.

```powershell
powershell -NoProfile -File scripts/setup-portable-models.ps1
```

This is an optional setup path. The local HTTP adapter is tested against a controlled protocol fixture; real model inference still needs successful downloads and live validation. No paid endpoint is used. The small model is a hardware-friendly starting point, not an accuracy claim.

## Development status

The current implementation includes a persistent SQLite incident store, temporal graph retrieval, a rule-based TAGR routing baseline, local browser dashboard, and actual MCP stdio tool discovery/calls. Learned TAGR, trace-derived real topology, A2A, verified self-healing and large held-out evaluation remain future work.

The GitHub Actions configuration is preserved in docs/github-actions-tests.yml as a template, not an active workflow. The current GitHub authorization lacks workflow scope.



### Motion-enhanced command center

The responsive dashboard includes a pointer-reactive assistant, investigation-driven animated notification bell, evidence visualization, searchable history, JSON export, and accessible reduced-motion controls. See [frontend motion notes and browser QA](docs/frontend-motion.md).

### Incident workbench

The application now opens into a telemetry-first workbench with a real recorded metric chart, interactive cutoff timeline, sortable evidence table and a compact animated investigation summary. See [design system](DESIGN.md) and [workbench implementation and QA](docs/workbench-redesign.md).

### Scroll-led experience

NexusOps now opens with an animated signal illustration and a spacious, vertically staged workflow: recorded telemetry, investigation results, evidence ranking and incident history. Native scroll reveals, parallax and motion controls work without paid dependencies. See [scroll experience notes](docs/scroll-experience.md).

### Signal Studio frontend

A layered data-backed opening console, violet/copper visual identity, native feature slider, staggered lateral chapter transitions, pointer tilt and reduced-motion controls. See [Signal Studio implementation](docs/signal-studio.md).

### Recorded signal playback

The opening telemetry console now supports interactive replay, pause, sample scrubbing and a fault-injection pulse using real recorded data. See [signal playback](docs/signal-playback.md).

### Animated workspace access

By default the local dashboard now opens a first-owner setup or sign-in screen, featuring the pointer- and caret-reactive NexusOps Sentinel. Use a unique local password. Authentication state stays in ignored local files; the app remains loopback-only. See [workspace access](docs/workspace-access.md) for security scope and isolated demo testing.

### Integrated agentic backend

The MCP-backed LangGraph engine is now connected to a protected local AI investigation endpoint. It uses rule-based adaptive graph/hybrid retrieval with explicitly supplied topology, evidence validation, and persistent results. The existing statistical dashboard remains usable independently. See [integrated engine](docs/integrated-engine.md) for launch, evaluation and verification limitations.

### Live graph-backed AI milestone

Local Qwen and Nomic inference, a separately running read-only A2A verifier, trace-derived graph snapshots, a selectable experimental AI engine, operator-reviewed incident memory and an isolated recovery simulation are implemented. See [live AI milestone](docs/live-ai-milestone.md) for measured results, reproducibility and limitations. The small model is not yet reliable across the broader development set; the TAGR training pilot did not yield a learned policy.

### Expanded evaluation and recovery lab

The evidence engine now preserves the strongest measured anomaly, retrieves upstream and downstream trace evidence, and integrates operator-reviewed historical context. A disposable loopback HTTP worker lab demonstrates health-checked replacement and rollback. The diverse repetition-held-out evaluation covers 15 cases across five services: local AI Hit@1 80%, statistical baseline 93.3%, graph retrieval MRR 0.967. The learned router was fitted but did not beat the rule-based graph path; it is not the default. See [evaluation and recovery notes](docs/diverse-evaluation.md).

## One-command Windows deployment

Run `Start-NexusOps.cmd` on Windows x64 with Python 3.12 and the official Microsoft Visual C++ x64 runtime installed. It prepares missing pinned assets, starts four authenticated/loopback-only services and monitors their health. Open http://127.0.0.1:8765/ after the readiness message. See [deployment guide](docs/deployment.md) for isolated smoke tests, ports, backups and security limits. The live deployment smoke passed with real GraphRAG and A2A verification. No public hosting or cloud billing is configured.

## Public portfolio demo

The browser-only public edition lives in `docs/`. It recalculates the statistical RCA baseline from three checksum-verified public RCAEval metric cases, preserves the dashboard interaction, and holds investigation history only for the current page session. The full private LLM/MCP/A2A edition remains available through `Start-NexusOps.cmd`. See [public edition and hosting instructions](docs/public-edition.md). GitHub Pages publishing must be enabled before a public URL is considered live.

### Release audit and backup

See [release audit](docs/release-audit.md) for the verified local deployment, fixes, public parity check, account-aware backup and remaining external configuration gates. Run `Start-NexusOps.cmd --backup` to back up local account and incident databases without starting services. Google OAuth credentials and public hosting activation are not included in the repository.
