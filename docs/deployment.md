# Deploy NexusOps AI (Windows x64)

## Verified target
Local-first, single-owner Windows 10/11 x64 workstation deployment. The verified full stack uses Python 3.12, pinned package versions, llama.cpp CPU inference, Qwen2.5-0.5B-Instruct and Nomic embeddings, LangGraph, MCP, A2A verifier and SQLite. All services bind only to 127.0.0.1. This is not a public multi-tenant service, nor a claim of enterprise production security.

## Installation and startup
Install Python 3.12 x64 and Microsoft's free Visual C++ Redistributable x64 from their official sources. Git is needed to clone the repository. From the repo folder run:

    Start-NexusOps.cmd

The script creates a project-local virtual environment if needed, installs requirements-lock.txt, checks dependencies, downloads missing pinned model artifacts and prepares the default real RCAEval dataset. Downloads require internet access; normal runs use local data and models. If a previous environment exists but dependencies are missing, run:

    .venv\Scripts\python.exe -m pip install -r requirements-lock.txt

Wait for NEXUSOPS_READY and open http://127.0.0.1:8765/. Set up a unique local owner password on first launch, or use the existing account. Ctrl+C in the launcher terminal stops its four child services. Existing account and incident history are stored in runs/auth.sqlite and runs/incidents.sqlite. Restart invalidates active login sessions, not accounts/history.

## Ports and data
Dashboard 8765; chat 8766; embeddings 8767; verifier 8771. Each must be free before startup. The supervisor refuses occupied ports instead of killing processes. For an independent instance use --port, --chat-port, --embed-port, --verifier-port and a different --state directory. Never use an existing history for a different dataset with overlapping anonymous case IDs.

    Start-NexusOps.cmd --root data/trace_diverse/holdout/blind --state runs/trace-workspace --port 8870 --chat-port 8871 --embed-port 8872 --verifier-port 8873

Prepare that optional trace dataset beforehand with python -m nexusops.trace_benchmark --root data/trace_diverse --diverse.

## Operational checks and security
The launcher verifies the pinned archive and weights and the extracted executable/DLL checksums, creates per-run random model API credentials and verifier credentials in an ignored temporary session directory, disables the built-in model web UI and its MCP proxy, checks model health and verifier discovery before the protected dashboard starts, and monitors owned subprocesses. On an ordinary shutdown or startup exception it terminates its own subprocesses and cleans temporary credentials. A force-kill or power loss may leave processes or temporary files; do not delete unrelated files or stop unknown listeners. The /healthz endpoint reveals only status. Application requests require local Host and same-origin checks, authentication for data and state changes, scrypt password hashes and short-lived server-side sessions. Local model inference requires the generated bearer token. This does not isolate other applications running under the same OS user. No public access, TLS termination, SSO, password recovery, hostile multi-user isolation or unattended Windows-service installation is claimed.

For a deployment smoke test (disposable account and history, no mutation of real incident history):
    .venv\Scripts\python.exe -m nexusops.deploy --port 8870 --chat-port 8871 --embed-port 8872 --verifier-port 8873 --root data/trace_diverse/holdout/blind --state runs/deploy-qa --smoke

Without the optional trace dataset, omit --root to use the prepared default dataset. Tests verify unauthorized chat/embedding calls are denied, account setup, authenticated real investigation through A2A, persistence, logout, and shutdown. Output logs are in the chosen state directory. Keep logs, data, model weights, account DB and token files private.

## Backup
Use SQLite's backup API (not raw copies while the database is active); store backups in a private directory. Backups contain password digests and incident records. Stop the application before restoring a selected backup to the matching state path. Do not include state or backup files in GitHub.

## Public hosting
A private single-owner instance can be accessed through an already authorized SSH tunnel on a trusted remote machine, forwarding the dashboard loopback port, without exposing the underlying model ports. Public web hosting is not configured: it requires an explicitly chosen hosting account, a separate clean dataset/owner store, HTTPS, trusted ingress, resource limits and a more extensive security review. Free hosting limits and persistence vary; no paid plan or public exposure has been authorized. Docker and WSL are not installed on the tested Windows machine, so container deployment is not yet validated.

## Research caveats
The best measured held-out diagnosis baseline is statistical (14/15); the local AI scored 12/15 on the same repetition holdout. Graph retrieval MRR was 0.967; learned TAGR was 0.756, so the learned router remains opt-in. A2A implements a tested synchronous v0.3 message/send subset, not full conformance. Recovery is a disposable local worker lab. See docs/diverse-evaluation.md for full methodology.
