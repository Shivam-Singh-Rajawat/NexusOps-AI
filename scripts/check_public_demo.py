"""Cross-check the public browser engine against Python using checked-in public data only."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from nexusops.baseline import rank_metrics

def main():
    root=Path(__file__).resolve().parents[1]
    public=root/"docs/public-data"
    cases=json.loads((public/"manifest.json").read_text(encoding="utf8"))["cases"]
    refs={}
    for case in cases:
        data=json.loads((public/(case+".json")).read_text(encoding="utf8"))
        cols=data["columns"]
        rows=[dict(zip(cols,values)) for values in zip(*cols.values(),strict=True)]
        refs[case]=rank_metrics(rows,data["cutoff"])[:10]
    with tempfile.TemporaryDirectory(prefix="nexusops-public-parity-") as tmp:
        ref=Path(tmp)/"reference.json"
        ref.write_text(json.dumps(refs,allow_nan=False),encoding="utf8")
        subprocess.run(["node",str(root/"scripts/public-engine-qa.cjs"),str(ref)],cwd=root,check=True)
if __name__=="__main__":main()
