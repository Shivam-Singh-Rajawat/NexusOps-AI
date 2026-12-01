# Release audit — Windows local edition and static portfolio demo

Scope: preserve existing owner, accounts and incident history; no spending, Docker, WSL, public tunnel, or private-data upload. The application is a research/portfolio prototype, not a public production multi-tenant service.

## Reproduced defects and fixes

- Malformed review identifiers and missing metric files previously disconnected clients without a valid response. Review input is validated and unavailable local storage produces JSON 503 errors.
- A damaged extracted llama.cpp runtime previously failed even with --prepare. The launcher can repair it from the pinned verified archive and then re-verifies every member; --prepare is still required for repair.
- A partially installed virtual environment now retries installation of required packages when imports fail.
- Invalid optional Google configuration no longer prevents ordinary local login; OAuth is disabled with a secret-free warning.
- The OAuth token verifier rejects a multiple-audience token without the correct authorized party (azp). Locally signed test tokens verify signature/issuer/audience/expiry/nonce/email checks; network exchange is simulated, not a real Google consent test.
- The Google callback is tested at the actual HTTP boundary: replay is rejected, matching email never merges into an existing password account, and original history stays separate.
- Public demo parity can be checked on a clean checkout without runs/public-reference.json, using only checked-in public telemetry.
- Account-aware SQLite backup includes the owner and separate account databases, checks database integrity, and omits OAuth configuration and model credentials. It is a set of individual snapshots, not an atomic snapshot of the entire application; stop writes for a consistent cross-database snapshot.

## Launch, backup, verification

    Start-NexusOps.cmd
    .venv\Scripts\python.exe -m nexusops.deploy --backup
    .venv\Scripts\python.exe -m unittest discover -s tests -v
    .venv\Scripts\python.exe -m nexusops.mcp_smoke
    .venv\Scripts\python.exe -m scripts.check_public_demo

The full protected deployment smoke on a trace-backed case passed real local inference, GraphRAG routing, authenticated model calls, A2A verification, report persistence, logout and shutdown. No production incident data was used by that smoke.

## Account-side release gates

- Google sign-in: create a Web application OAuth client with callback http://127.0.0.1:8765/api/auth/google/callback and save its downloaded JSON in ignored runs/google-oauth.json; restart and test real consent. No OAuth secret belongs in the repository.
- Public demo: enable GitHub Pages, source main /docs, in repository settings; verify the published URL. The public demo is static statistical analysis only, not hosted LLM inference.

## Research limitations

Existing measured repeat-held-out results are 14/15 statistical diagnoses and 12/15 local AI diagnoses, with graph retrieval MRR 0.967 versus learned router 0.756. Learned TAGR is opt-in; no new performance claim is made. Full A2A conformance, independent multi-system validation, live enterprise telemetry and production security/recovery are outside the verified local portfolio release. Do not claim zero bugs or 100% production readiness.
