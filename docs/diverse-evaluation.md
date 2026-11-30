# Diverse trace evaluation and local recovery milestone

## Scope
NexusOps is a local-first experimental incident-analysis application. The established frontend and login remain intact; investigation reports now include a compact operator-review panel. The project uses no paid APIs.

## Evidence and model changes
The strongest measured numerical anomaly is retained in the retrieved context if semantic retrieval omitted it. Evidence carries the numeric anomaly score, and candidates are ordered by descending score before constrained Qwen evidence-ID selection. The model may still disagree or abstain; citations are not causal proof. On the original ten development cases this changed Hit@1 from 0.20 to 0.90 (9/10, coverage 1.0, mean 5.8594 s). This is tuning on a development set, not generalization.

## Expanded real-data evaluation
Pinned RCAEval RE2-OB revision 8b6c06a7a15bcecdbf70b611a13b789c5925dc17. Use:
    python -m nexusops.trace_benchmark --root data/trace_diverse --diverse
The two disjoint splits each include three cases per service for checkoutservice, currencyservice, emailservice, productcatalogservice and recommendationservice. Training uses repetition 1; holdout uses previously unused repetition 3. The selected fault categories are the first three in deterministic source order for each service. Across both splits, 11,824,638 source trace rows were processed. Each graph snapshot contains nine observed service edges, based on pre-injection spans. Oracle injection timestamps are supplied. This is a repetition holdout, not a service- or system-disjoint benchmark.

Directed recorded dependencies remain unchanged; graph retrieval now explores upstream and downstream neighbors, with time and observation filtering. The learned logistic routing model uses reachable-service fraction and anchor-evidence fraction. It was fit on 15 training cases with three strict graph wins, using reciprocal rank as the training target. The retrieval metric is distinct from LLM diagnosis accuracy. The learned router is optional, not the default.

## Reviewed context
The local dashboard offers explicit accept/reject review with an operator note. On another investigation, up to three accepted historical records are retrieved by hybrid search only if the current dataset fingerprint matches. Historical notes are explicitly separated from current evidence and never used as a causal citation or benchmark label. Older records without a fingerprint are excluded. No production user record was accepted during tests.

## Recovery laboratory
    python -m nexusops.worker_lab --approve-worker
    python -m nexusops.worker_lab --approve-worker --persistent-fault
A disposable Python HTTP service runs on an ephemeral loopback port in a temporary directory. Health checks actually return HTTP 503 or 200. Explicit approval permits launching a replacement. A failed candidate is terminated and the original worker retained; all spawned processes are cleaned up. No arbitrary command execution, host service replacement, production repair, Docker isolation or HPC changes.

## Verification
47 Python tests passed; MCP smoke and JavaScript syntax checks passed. Live Chrome QA passed the AI investigation, operator review, retrieval, existing layout and navigation. Some newly introduced tests initially failed because their new interface was missing, rather than satisfying a strict assertion-first TDD cycle. No claim of complete A2A protocol conformance, enterprise-grade security, automatic fault-time discovery or production self-healing.

## Final held-out results (15 cases, five services)

| Method | Hit@1 | MRR |
| --- | ---: | ---: |
| Statistical diagnosis baseline | 0.9333 | 0.9556 |
| Local Qwen single-hypothesis diagnosis, rule-based graph retrieval | 0.8000 | 0.8000 |
| Hybrid evidence retrieval (service ranking) | not reported | 0.7556 |
| Bidirectional graph evidence retrieval (service ranking) | not reported | 0.9667 |
| Learned TAGR evidence routing (service ranking) | not reported | 0.7556 |

The local AI returned a supported-identifier hypothesis on all 15 cases and averaged 8.5761 seconds per case; 12 were correct. The statistical baseline returned the correct top service for 14 of 15. The learned logistic router chose hybrid in all 15 held-out cases at its fixed threshold; it is fitted but does not improve retrieval, and stays disabled by default. Do not equate retrieval MRR with diagnostic accuracy. These are repeat-held-out measurements with known injection times, not prospective production results.

Reproduce with:
    python -m nexusops.agent_benchmark predict --directory data/trace_diverse/holdout --out runs/trace-diverse-ai.json
    python -m nexusops.agent_benchmark score --directory data/trace_diverse/holdout --out runs/trace-diverse-ai.json
    python -m nexusops.learned_tagr --root data/trace_diverse --out runs/tagr-diverse-report.json
