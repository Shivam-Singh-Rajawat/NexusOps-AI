# Public portfolio edition

The public demo is a static browser application. It uses the same dashboard as the Windows edition, with an isolated JavaScript median/MAD ranking engine. It downloads only three explicitly allowlisted public RCAEval benchmark cases. All metric ranking is recalculated in the visitor's browser. The app has no backend, no account creation, no remote model calls, no server-side storage and no recovery actions. Investigation history is held in memory until the page is refreshed. Reports can be exported to the visitor's device. Qwen, dense RAG, GraphRAG, MCP, A2A and the recovery lab remain in the full private local edition.

## Reproduce and test
From the repository root on Windows:

    .venv\Scripts\python.exe -m scripts.build_public_demo
    node scripts/public-engine-qa.cjs
    .venv\Scripts\python.exe -m http.server 8888 --bind 127.0.0.1 --directory docs
    node scripts/public-browser-qa.cjs

The build fetches original public metric parquet files at the pinned RCAEval revision and checks SHA-256 for each allowlisted case. It does not read any user incident history, account files, model files, local telemetry, labels, or tokens. Three cases have 721, 4201 and 721 samples respectively. The browser implementation's top ten metrics, scores, medians and sample counts match Python for all three cases, with a relative numeric tolerance of 1e-10. Source: [RCAEval dataset](https://huggingface.co/datasets/phamquiluan/RCAEval), MIT license included in public-data/LICENSE.txt. This is an interactive demo subset, not independent model evaluation.

## Free public hosting
The repository is public, so GitHub Pages can publish this static site at no charge. In repository Settings > Pages, select Deploy from a branch, main, /docs, and Save. GitHub Pages must be enabled by someone with repository settings access. GitHub's normal free limits apply. No Render or Vercel resources, payment method, Docker, WSL, or public tunnel to the laptop are required.

Expected URL after GitHub reports a successful Pages deployment:
https://shivam-singh-rajawat.github.io/NexusOps-AI/

Run the same Chrome checks against the actual published URL:
    node scripts/public-browser-qa.cjs https://shivam-singh-rajawat.github.io/NexusOps-AI/

Do not claim live deployment until that URL has been verified.
