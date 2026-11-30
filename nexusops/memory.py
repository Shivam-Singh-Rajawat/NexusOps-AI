"""Explicit operator review of local incident records; never used as benchmark truth."""
import argparse,json
from pathlib import Path
from .incident_store import IncidentStore
def reviewed_context(history,case_id,fingerprint,query,embed):
    from .retrieval import hybrid_search
    docs=[]
    for item in history.reviewed(case_id):
        findings=item["findings"];review=item["review"];diagnosis=findings.get("diagnosis",{})
        if review["decision"]!="accepted" or findings.get("dataset_fingerprint")!=fingerprint or diagnosis.get("status")!="hypothesis":continue
        docs.append({"id":item["id"],"text":diagnosis.get("reason","")+" "+review["note"],"observed_at":0,"incident_id":item["id"],"service":diagnosis.get("service"),"review_note":review["note"],"reviewed_at":review["reviewed_at"]})
    selected=hybrid_search(query,docs,embed,3) if docs else []
    return [{"incident_id":r["incident_id"],"service":r["service"],"review_note":r["review_note"],"reviewed_at":r["reviewed_at"],"relevance":r["score"],"type":"operator-reviewed historical context; not current evidence"} for r in selected]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,default=Path("runs/incidents.sqlite"))
    sub=p.add_subparsers(dest="command",required=True)
    r=sub.add_parser("review");r.add_argument("incident_id");r.add_argument("decision",choices=["accepted","rejected"]);r.add_argument("note")
    l=sub.add_parser("list");l.add_argument("case_id")
    a=p.parse_args();store=IncidentStore(a.db)
    if a.command=="review":store.review(a.incident_id,a.decision,a.note);print("Operator review saved")
    else:print(json.dumps(store.reviewed(a.case_id),indent=2))
if __name__=="__main__":main()
