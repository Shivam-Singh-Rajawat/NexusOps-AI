"""Anonymized development-set benchmark; no labels enter rank_cases."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import re
from urllib.request import urlopen
from .baseline import rank_metrics, service_ranks, evaluate

REVISION = "8b6c06a7a15bcecdbf70b611a13b789c5925dc17"
BASE = "https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/" + REVISION + "/"

def select_cases(records, per_fault=2):
    counts, seen, selected = {}, set(), []
    for r in sorted(records, key=lambda x: x["case"]):
        if r["dataset"] != "RE1-OB":
            continue
        f, s = r["fault"], r["root_cause_service"]
        if counts.get(f,0) >= per_fault or (f,s) in seen:
            continue
        counts[f] = counts.get(f,0)+1
        seen.add((f,s))
        selected.append(r)
    return selected

def rank_cases(manifest, directory):
    result = {}
    for task in manifest:
        ident = task["id"]
        if not re.fullmatch(r"case-[0-9]{3,}",ident) or ident in result:
            raise ValueError("Invalid or duplicate case identifier")
        with (directory / (ident+".csv")).open(encoding="utf-8-sig",newline="") as f:
            rows = list(csv.DictReader(f))
        result[ident] = service_ranks(rank_metrics(rows,task["cutoff"]))
    return result

def _fetch(relative):
    with urlopen(BASE + relative, timeout=60) as response:
        return response.read()

def prepare(directory, per_fault=2):
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pyarrow.csv as pc
    blind, private = directory/"blind", directory/"labels"
    blind.mkdir(parents=True,exist_ok=True)
    private.mkdir(parents=True,exist_ok=True)
    idx = pq.read_table(pa.BufferReader(_fetch("cases.parquet"))).to_pylist()
    records = select_cases(idx,per_fault)
    if len(records) != 5*per_fault:
        raise ValueError("Unexpected development-set size")
    random.Random(20261130).shuffle(records)
    manifest, labels, provenance = [], {}, []
    for i, r in enumerate(records,1):
        ident = f"case-{i:03}"
        source = r["case"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", source):
            raise ValueError("Invalid upstream case name")
        raw = _fetch(source+"/metrics.parquet")
        table = pq.read_table(pa.BufferReader(raw))
        pc.write_csv(table, blind/(ident+".csv"))
        manifest.append({"id":ident,"cutoff":int(r["inject_time"])})
        labels[ident] = r["root_cause_service"]
        provenance.append({"id":ident,"upstream_case":source,"sha256":hashlib.sha256(raw).hexdigest()})
        print("Prepared",ident,flush=True)
    for path, obj in [(blind/"manifest.json",manifest),(private/"truth.json",labels),
                      (private/"provenance.json",{"revision":REVISION,"cases":provenance})]:
        path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
    return len(manifest)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["prepare","predict","score"])
    parser.add_argument("--directory",type=Path,default=Path("data/dev"))
    parser.add_argument("--out",type=Path,default=Path("runs/dev_predictions.json"))
    args=parser.parse_args()
    if args.command=="prepare":
        print("Prepared development cases:",prepare(args.directory))
    elif args.command=="predict":
        blind=args.directory/"blind"
        result=rank_cases(json.loads((blind/"manifest.json").read_text()),blind)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print("Predicted",len(result),"cases")
    else:
        result=evaluate(json.loads(args.out.read_text()),json.loads((args.directory/"labels"/"truth.json").read_text()))
        result.update({"split":"development-smoke-test","cutoff":"oracle injection timestamp","method":"median-mad-shift-v0.1"})
        report=args.out.with_name("dev_scores.json")
        report.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()


