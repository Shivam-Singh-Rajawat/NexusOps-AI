"""Prepare distinct, pinned trace-backed development and held-out cases."""
import argparse,hashlib,json,re
from pathlib import Path
from .benchmark import _fetch, REVISION
from .trace_topology import edges_at_cutoff

def prepare(root):
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pyarrow.csv as pc
    records=pq.read_table(pa.BufferReader(_fetch("cases.parquet"))).to_pylist()
    rows=[r for r in records if r["dataset"]=="RE2-OB" and r["has_traces"] and r["n_traces"]>0]
    # Disjoint repetitions; one fixed pair per fault type, sorted without looking at outcomes.
    for name,rep in [("train",1),("holdout",2)]:
        blind=root/name/"blind";private=root/name/"labels"
        blind.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
        selected={}
        for r in sorted(rows,key=lambda r:r["case"]):
            if r["repetition"]==rep:selected.setdefault(r["fault"],r)
        manifest=[];labels={};provenance=[]
        for i,r in enumerate(selected.values(),1):
            ident=f"case-{i:03}";source=r["case"]
            if not re.fullmatch(r"[A-Za-z0-9_-]+",source):raise ValueError("Invalid source name")
            raw=_fetch(source+"/metrics.parquet");traces=_fetch(source+"/traces.parquet")
            table=pq.read_table(pa.BufferReader(raw))
            pc.write_csv(table,blind/(ident+".csv"))
            cutoff=int(r["inject_time"])
            spans=pq.read_table(pa.BufferReader(traces),columns=["traceID","spanID","parentSpanID","serviceName","startTimeMillis"])
            edges=edges_at_cutoff(spans.to_pylist(),cutoff)
            (blind/(ident+".graph.json")).write_text(json.dumps(edges,indent=2)+"\n",encoding="utf8")
            manifest.append({"id":ident,"cutoff":cutoff})
            labels[ident]=r["root_cause_service"]
            provenance.append({"id":ident,"source":source,"metric_sha256":hashlib.sha256(raw).hexdigest(),"trace_sha256":hashlib.sha256(traces).hexdigest(),"edges":len(edges),"trace_rows":spans.num_rows})
            print(name,ident,"edges",len(edges),"trace rows",spans.num_rows,flush=True)
        for path,obj in [(blind/"manifest.json",manifest),(private/"truth.json",labels),(private/"provenance.json",{"revision":REVISION,"cases":provenance})]:
            path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("data/trace_eval"));prepare(p.parse_args().root)
