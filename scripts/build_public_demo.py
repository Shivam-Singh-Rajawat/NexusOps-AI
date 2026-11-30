"""Build only public assets from pinned upstream RCAEval data, never private runs."""
import hashlib,json,math
from pathlib import Path
from io import BytesIO
from nexusops.benchmark import _fetch, REVISION
from nexusops.baseline import rank_metrics
import pyarrow.parquet as pq

OUT=Path("docs/public-data")
CASES=[
("case-001","re1ob_cartservice_disk_1","b8f5e6fd3159fe0676c746242c36253e006d704f0860ffa28eab2b3b7a5b24cf"),
("case-002","re1ob_adservice_mem_1","b04456039f127327a014ab4c4a68f137da1d7fb788818dd2a3e2ac2b5835d6e3"),
("case-005","re1ob_cartservice_loss_1","3d088f01dddf26ef0890c53237f9ded4cf122ef43d9d34f046fc56665c790e50")]
def write(path,obj):path.write_text(json.dumps(obj,allow_nan=False,separators=(",",":"))+"\n",encoding="utf8")
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    idx={r["case"]:r for r in pq.read_table(BytesIO(_fetch("cases.parquet"))).to_pylist()}
    reference={}
    for ident,source,sha in CASES:
        raw=_fetch(source+"/metrics.parquet")
        if hashlib.sha256(raw).hexdigest()!=sha:raise RuntimeError("Upstream checksum mismatch")
        table=pq.read_table(BytesIO(raw));cols={}
        for name in table.column_names:
            cols[name]=[float(v) if v is not None and math.isfinite(float(v)) else None for v in table[name].to_pylist()]
        cutoff=int(idx[source]["inject_time"])
        data={"id":ident,"cutoff":cutoff,"columns":cols}
        write(OUT/(ident+".json"),data)
        reference[ident]=rank_metrics(table.to_pylist(),cutoff)[:10]
        print("PUBLIC SOURCE VERIFIED",ident,table.num_rows,len(cols),flush=True)
    write(OUT/"manifest.json",{"cases":[c[0] for c in CASES],"source":"RCAEval RE1-OB, MIT","revision":REVISION})
    Path("runs").mkdir(exist_ok=True);write(Path("runs/public-reference.json"),reference)
    s=Path("nexusops/dashboard.html").read_text(encoding="utf8")
    start=s.index("async function api(path,options={})")
    stop=s.index("function status(ok)",start)
    s=s[:start]+"async function api(path,options={}){return NexusPublic.api(path,options)}\n"+s[stop:]
    s=s.replace("<script>","<script src=\"public-engine.js\"></script><script>",1)
    s=s.replace('<option value="agentic">Local AI (experimental)</option>','')
    s=s.replace("installLogout();","// Public edition does not expose identity or private APIs.")
    for a,b in [("Local connected","Browser ready"),("Local-first research workspace","Public browser demo"),(" / local"," / public demo"),("Saved locally","Session history"),("Recent local records","Recent session records"),("saved local diagnostic records","session diagnostic records"),("local investigation records","session investigation records"),("saved locally.","saved in this browser session."),("Local research prototype. Read-only statistical diagnostics.","Public portfolio demo. Real statistical computation in your browser; no server LLM or private account access.")]:
        s=s.replace(a,b)
    banner='<div style="padding:12px 20px;background:#282237;color:#faf6ff;text-align:center;font-size:13px;border-bottom:1px solid #40354e">PUBLIC DEMO &middot; Real RCAEval metrics, browser-computed statistical RCA. Session-only history. Full Qwen / GraphRAG / MCP / A2A stack runs locally. <a href="https://github.com/Shivam-Singh-Rajawat/NexusOps-AI" style="color:#c7b5ff;text-decoration:underline">Source &amp; installation</a> &middot; <a href="https://huggingface.co/datasets/phamquiluan/RCAEval" style="color:#c7b5ff;text-decoration:underline">Dataset (MIT)</a></div>'
    s=s.replace("<body>","<body>"+banner,1)
    if banner not in s:raise RuntimeError("Missing public disclosure")
    Path("docs/index.html").write_text(s,encoding="utf8")
    Path("docs/.nojekyll").touch()
if __name__=="__main__":main()
