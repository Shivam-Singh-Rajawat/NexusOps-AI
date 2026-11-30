"""Local, dependency-free diagnostic CLI."""
import argparse
import csv
import json
from pathlib import Path
from .baseline import rank_metrics, service_ranks, evaluate

def main():
    parser = argparse.ArgumentParser(prog="nexusops")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Synthetic smoke test; not a research benchmark")
    run = sub.add_parser("diagnose", help="Rank metrics in a blind CSV")
    run.add_argument("csv", type=Path)
    run.add_argument("--cutoff", type=float, required=True)
    run.add_argument("--out", type=Path)
    score = sub.add_parser("evaluate")
    score.add_argument("predictions", type=Path)
    score.add_argument("labels", type=Path)
    args = parser.parse_args()
    if args.command == "evaluate":
        result = evaluate(json.loads(args.predictions.read_text(encoding="utf-8-sig")),
                          json.loads(args.labels.read_text(encoding="utf-8-sig")))
    else:
        if args.command == "demo":
            rows = [{"time": i, "db_cpu": 10+i%2 if i<6 else 90+i%2,
                     "web_cpu": 20+i%2} for i in range(12)]
            cutoff = 6
        else:
            with args.csv.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames or "time" not in reader.fieldnames:
                    parser.error("CSV requires a numeric time column")
                if len(set(reader.fieldnames)) != len(reader.fieldnames):
                    parser.error("CSV has duplicate columns")
                rows = list(reader)
            cutoff = args.cutoff
        ranks = rank_metrics(rows, cutoff)
        result = {"source": "synthetic-demo" if args.command == "demo" else "telemetry-csv",
                  "method":"median-mad-shift-v0.1", "cutoff":cutoff,
                  "service_ranking":service_ranks(ranks), "metrics":ranks,
                  "status":"ranked" if service_ranks(ranks) else "insufficient_evidence"}
    output = json.dumps(result, indent=2, allow_nan=False)
    if getattr(args, "out", None):
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output+"\n", encoding="utf-8")
    print(output)

if __name__ == "__main__":
    main()

