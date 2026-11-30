"""Evidence-grounded local incident diagnosis; no access to benchmark labels."""
import argparse
import csv
import json
from pathlib import Path
from .baseline import rank_metrics
from .retrieval import hybrid_search,validate_diagnosis
from .local_llm import Ollama
from .llamacpp import LlamaCpp

def investigate(rows,cutoff,client,k=5):
    ranks=rank_metrics(rows,cutoff)
    services=sorted({r["service"] for r in ranks})
    evidence=[{"id":f"metric-{i:03}","text":f"{r['metric']}: median before {r['before_median']:.4g}, after {r['after_median']:.4g}, robust shift score {r['score']:.4g}",
               "observed_at":max(float(row["time"]) for row in rows),"service":r["service"]} for i,r in enumerate(ranks[:20],1) if r["score"]>0]
    if not evidence:
        return {"diagnosis":validate_diagnosis({},[],services),"evidence":[]}
    selected=hybrid_search("abnormal service metrics large changes latency CPU memory errors",evidence,client.embed,k)
    answer=client.diagnose(selected,services)
    return {"diagnosis":validate_diagnosis(answer,selected,services),"evidence":selected,
            "model":client.model,"embedding_model":client.embedding_model}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("csv",type=Path); p.add_argument("--cutoff",type=float,required=True)
    p.add_argument("--out",type=Path); p.add_argument("--backend",choices=["ollama","llama"],default="ollama"); args=p.parse_args()
    with args.csv.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    result=investigate(rows,args.cutoff,LlamaCpp() if args.backend=="llama" else Ollama())
    output=json.dumps(result,indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(output+"\n",encoding="utf-8")
    print(output)

if __name__=="__main__":
    main()


