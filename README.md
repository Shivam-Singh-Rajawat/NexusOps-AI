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

The graph retrieval module is currently independently tested; its integration into the full live LLM workflow is in development.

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
| Automated tests | 19 passing |
| MCP protocol smoke test | Passed |

The development subset uses known fault-injection timestamps. These preliminary scores are not held-out generalization results. The statistical baseline does not establish causal proof. See [development log](docs/development-log.md) for methodology and limitations.

## Technology stack

Python · LangGraph · MCP · BM25 · dense-vector retrieval · temporal knowledge graphs · PyArrow · Ollama adapter · RCAEval

## Current release status

The CPU diagnostic CLI, benchmark pipeline, graph and retrieval modules, LangGraph workflow (tested with controlled model responses), and MCP telemetry tools are working. Live Qwen inference and dense embedding integration require a completed local Ollama installation and live validation.

Planned work: learned TAGR retrieval routing, trace-derived topology, persistent memory, independent A2A agents, sandbox-only remediation, a web dashboard and larger held-out benchmark evaluation.

NexusOps is a research prototype, not a production incident-response or autonomous repair system. It does not modify external infrastructure. No private telemetry, datasets, model weights or credentials are included in this repository.

## References

- RCAEval: https://github.com/phamquiluan/RCAEval
- Dataset: https://huggingface.co/datasets/phamquiluan/RCAEval
- AIOpsLab: https://github.com/microsoft/AIOpsLab
- Model Context Protocol: https://modelcontextprotocol.io/

