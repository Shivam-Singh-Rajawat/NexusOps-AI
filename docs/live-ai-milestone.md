# Live AI and graph-backed milestone

Verified local Windows llama.cpp, Qwen2.5-0.5B-Instruct Q4_K_M and Nomic embedding inference. The runtime dependency is resolved. Compact constrained evidence-ID selection prevents truncated free-text JSON from aborting a run. The response explanation is rendered from selected observations, not invented by the model. The verifier checks citation existence and at least one cited metric for the proposed service; this is not causal verification. An abstention remains explicit.

## Measurements (local CPU)
- Original ten RE1-OB development cases: compact Qwen selection, Hit@1 0.20, coverage 1.00, mean 4.6938 seconds. Previous statistical-only development baseline Hit@1 1.00. The original unconstrained model benchmark failed on malformed JSON; do not report a score for that failed run.
- Trace-backed RE2-OB pilot: six repetition-1 cases and six repetition-2 cases, one per fault type, all checkoutservice. Each case has nine trace-derived service edges. Edges are derived from parent/child spans within the 600-second pre-injection window, not from labels. The snapshot is valid at the supplied cutoff, not evidence of a continuously valid topology.
- Repeat holdout rule-based graph/hybrid routing with local Qwen: 6/6 correct, coverage 1.00, mean 5.5495 seconds. This is a narrow single-service pilot with oracle injection timestamps, NOT a generalization claim.
- Supervised TAGR prototype: five graph-eligible train examples, zero strict graph wins under reciprocal-rank training target, resulting in a constant hybrid policy. Holdout retrieval MRR: hybrid 0.8333, graph/hybrid 1.0000, constant policy 0.8333. Do not describe this as successful learned TAGR. Default remains rule-based. No holdout labels used to fit the router.

## Commands
Run these in separate terminals at the project root with the virtual environment.
1. python -m nexusops.model_runtime
2. python -m nexusops.a2a_verify
3. python -m nexusops.dashboard --a2a-token-file runs/a2a-verifier.token

The existing dashboard includes a statistical/local AI mode selector. The local AI report displays the actual model's hypothesis or abstention rather than silently substituting the statistical result. The A2A verifier is a separate loopback, bearer-protected stateless v0.3 JSON-RPC message/send subset. It is not a full A2A implementation or independently reasoning LLM. Token file stays in ignored runs/. Model servers are loopback-only but presently have no API key; do not expose their ports.

Trace pilot reproducibility:
    python -m nexusops.trace_benchmark
    python -m nexusops.engine case-001 --root data/trace_eval/train/blind --a2a-token-file runs/a2a-verifier.token
    python -m nexusops.agent_benchmark predict --directory data/trace_eval/holdout --out runs/trace-holdout-rule.json
    python -m nexusops.agent_benchmark score --directory data/trace_eval/holdout --out runs/trace-holdout-rule.json
    python -m nexusops.learned_tagr

For a trace-specific dashboard use --root data/trace_eval/holdout/blind --db runs/trace-holdout-incidents.sqlite and a different port. Never mix histories between datasets whose anonymous case identifiers overlap. The optional --router runs/tagr-pilot.json loads the pilot policy, not recommended as default.

## Operator review and recovery
python -m nexusops.memory --db runs/incidents.sqlite review INCIDENT_ID accepted "Operator reviewed evidence"
python -m nexusops.memory --db runs/incidents.sqlite list case-001

Operator review records are separate from diagnostic hypotheses. They are not automatic facts, not benchmark truth, and are not yet injected into RAG. No user incident was marked accepted by development tests.

python -m nexusops.recovery --approve-simulation
python -m nexusops.recovery --approve-simulation --persistent-fault

Recovery is an isolated in-memory state-machine demonstration of approval, precheck, allowed simulated replacement, postcheck, and rollback. No host commands or real infrastructure modifications.

## Verification and remaining gaps
41 Python tests, MCP stdio smoke, JavaScript syntax, actual live A2A/GraphRAG CLI, live AI HTTP save. New tests for compact model output and service citation checks, trace extraction, A2A HTTP, router, reviewed memory, rollback. Some new-module tests initially failed on missing imports, not a fully recorded assertion-first red-green cycle. Remaining: stronger model, diverse independently held-out graph dataset and route training, retrieval of reviewed memory, real isolated microservice recovery sandbox, full A2A conformance and hardened production security. No paid services.
