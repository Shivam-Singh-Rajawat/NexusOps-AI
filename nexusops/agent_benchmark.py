"""Evaluate the agentic engine without providing ground truth to inference."""
import argparse
import json
import os
import time
from pathlib import Path
from .engine import investigate_case
from .tool_store import TelemetryStore
from .baseline import evaluate

def predict(root,out):
    os.environ["LANGSMITH_TRACING"]="false"
    os.environ["LANGCHAIN_TRACING_V2"]="false"
    store=TelemetryStore(root)
    cases={}
    for case in store.cases():
        started=time.monotonic()
        result=investigate_case(root,case)
        cases[case]={"diagnosis":result["diagnosis"],"route":result["route"],"trace":result["trace"],
                     "model":result["model"],"embedding_model":result["embedding_model"],
                     "seconds":round(time.monotonic()-started,3)}
        print(case,cases[case]["diagnosis"]["status"],flush=True)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(cases,indent=2,allow_nan=False)+"\n",encoding="utf8")
    return cases

def score(cases,labels):
    predictions={case:[r["diagnosis"]["service"]] if r["diagnosis"]["status"]=="hypothesis" else [] for case,r in cases.items()}
    scores=evaluate(predictions,labels)
    scores["coverage"]=sum(bool(predictions.get(k)) for k in labels)/len(labels)
    scores["mean_seconds"]=sum(r["seconds"] for k,r in cases.items() if k in labels)/max(1,sum(k in labels for k in cases))
    scores["method"]="single verified LLM hypothesis; abstentions count as misses"
    return scores

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["predict","score"])
    p.add_argument("--directory",type=Path,default=Path("data/dev"))
    p.add_argument("--out",type=Path,default=Path("runs/agentic_predictions.json"))
    args=p.parse_args()
    if args.command=="predict":predict(args.directory/"blind",args.out)
    else:
        result=score(json.loads(args.out.read_text(encoding="utf8")),json.loads((args.directory/"labels"/"truth.json").read_text(encoding="utf8")))
        print(json.dumps(result,indent=2))
if __name__=="__main__":main()
