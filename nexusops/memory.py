"""Explicit operator review of local incident records; never used as benchmark truth."""
import argparse,json
from pathlib import Path
from .incident_store import IncidentStore
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,default=Path("runs/incidents.sqlite"))
    sub=p.add_subparsers(dest="command",required=True)
    r=sub.add_parser("review");r.add_argument("incident_id");r.add_argument("decision",choices=["accepted","rejected"]);r.add_argument("note")
    l=sub.add_parser("list");l.add_argument("case_id")
    a=p.parse_args();store=IncidentStore(a.db)
    if a.command=="review":store.review(a.incident_id,a.decision,a.note);print("Operator review saved")
    else:print(json.dumps(store.reviewed(a.case_id),indent=2))
if __name__=="__main__":main()
