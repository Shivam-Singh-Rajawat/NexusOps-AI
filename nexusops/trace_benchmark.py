"""Prepare distinct, pinned trace-backed development and held-out cases."""
import argparse,hashlib,json,re
from pathlib import Path
from .benchmark import _fetch, REVISION
from .trace_topology import edges_at_cutoff

def select_trace_cases(records,repetition,per_service=3):
    selected={}
    for r in sorted(records,key=lambda r:r["case"]):
        if r["dataset"]!="RE2-OB" or r["repetition"]!=repetition or not r["has_traces"] or not r["n_traces"]:continue
        group=selected.setdefault(r["root_cause_service"],{})
        if len(group)<per_service:group.setdefault(r["fault"],r)
    return [r for group in selected.values() for r in group.values()]

def prepare(root,diverse=False):
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pyarrow.csv as pc
    records=pq.read_table(pa.BufferReader(_fetch("cases.parquet"))).to_pylist()
    rows=[r for r in records if r["dataset"]=="RE2-OB" and r["has_traces"] and r["n_traces"]>0]
    # Disjoint repetitions; one fixed pair per fault type, sorted without looking at outcomes.
    for name,rep in [("train",1),("holdout",3 if diverse else 2)]:
        blind=root/name/"blind";private=root/name/"labels"
        blind.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
        selected={}
        for r in sorted(rows,key=lambda r:r["case"]):
            if r["repetition"]==rep:selected.setdefault(r["fault"],r)
        manifest=[];labels={};provenance=[]
        records_for_split=select_trace_cases(rows,rep) if diverse else list(selected.values())
        def process(pair):
            i,r=pair
            ident=f"case-{i:03}";source=r["case"]
            if not re.fullmatch(r"[A-Za-z0-9_-]+",source):raise ValueError("Invalid source name")
            raw=_fetch(source+"/metrics.parquet");traces=_fetch(source+"/traces.parquet")
            table=pq.read_table(pa.BufferReader(raw))
            pc.write_csv(table,blind/(ident+".csv"))
            cutoff=int(r["inject_time"])
            spans=pq.read_table(pa.BufferReader(traces),columns=["traceID","spanID","parentSpanID","serviceName","startTimeMillis"])
            edges=edges_at_cutoff(spans.to_pylist(),cutoff)
            (blind/(ident+".graph.json")).write_text(json.dumps(edges,indent=2)+"\n",encoding="utf8")
            prov={"id":ident,"source":source,"metric_sha256":hashlib.sha256(raw).hexdigest(),"trace_sha256":hashlib.sha256(traces).hexdigest(),"edges":len(edges),"trace_rows":spans.num_rows}
            print(name,ident,"edges",len(edges),"trace rows",spans.num_rows,flush=True)
            return {"id":ident,"cutoff":cutoff},r["root_cause_service"],prov
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=3) as pool:
            for entry,label,prov in pool.map(process,enumerate(records_for_split,1)):
                manifest.append(entry);labels[entry["id"]]=label;provenance.append(prov)
        for path,obj in [(blind/"manifest.json",manifest),(private/"truth.json",labels),(private/"provenance.json",{"revision":REVISION,"cases":provenance})]:
            path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("data/trace_eval"));p.add_argument("--diverse",action="store_true");a=p.parse_args();prepare(a.root,a.diverse)
