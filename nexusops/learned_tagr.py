"""Pilot supervised route selector; labels are used offline only."""
import argparse, json, math
from pathlib import Path

def sigmoid(z):
    return 1/(1+math.exp(-max(-60,min(60,z))))

def fit_router(examples):
    if not examples:raise ValueError("No training examples")
    labels=[int(y) for _,y in examples]
    if len(set(labels))==1:return {"kind":"constant","choice":labels[0],"n":len(labels)}
    w=[0.]*len(examples[0][0])
    for _ in range(400):
        grad=[0.]*len(w)
        for x,y in examples:
            err=sigmoid(sum(a*b for a,b in zip(x,w)))-y
            for i,v in enumerate(x):grad[i]+=err*v
        for i in range(len(w)):w[i]-=.2*(grad[i]/len(examples)+(.01*w[i] if i else 0))
    return {"kind":"logistic","weights":w,"n":len(labels)}

def choose_route(model,x,has_graph):
    if not has_graph:return "hybrid"
    if model["kind"]=="constant":choice=model["choice"]
    elif model["kind"]=="logistic":
        if len(x)!=len(model["weights"]):raise ValueError("Feature mismatch")
        choice=sigmoid(sum(a*b for a,b in zip(x,model["weights"])))>=.5
    else:raise ValueError("Unknown router")
    return "graph_hybrid" if choice else "hybrid"

def features(documents,neighbors,anchor):
    services={d["service"] for d in documents}
    return [1.,len(set(neighbors)&services)/max(1,len(services)),sum(d["service"]==anchor for d in documents)/max(1,len(documents))]

def collect(root):
    from .tool_store import TelemetryStore
    from .temporal_graph import TemporalGraph
    from .llamacpp import LlamaCpp
    from .graph_retrieval import graph_retrieve
    from .retrieval import hybrid_search
    from .engine import read_evidence
    import asyncio
    store=TelemetryStore(root);client=LlamaCpp();out={}
    query="abnormal service latency CPU memory errors"
    for case in store.cases():
        state=asyncio.run(read_evidence(root,case));cutoff=state["cutoff"];known=state["observed_at"]
        docs=[{"id":f"metric-{i:03}","text":f"{r['metric']}: median before {r['before_median']:.4g}, after {r['after_median']:.4g}, robust shift {r['score']:.4g}","observed_at":known,"service":r["service"]} for i,r in enumerate(state["ranks"][:20],1) if r["score"]>0]
        graph=TemporalGraph(json.loads((root/(case+".graph.json")).read_text(encoding="utf8")))
        anchor=docs[0]["service"] if docs else ""
        neighbors=graph.neighbors(anchor,cutoff,known,3,bidirectional=True)
        hybrid=hybrid_search(query,docs,client.embed,5,as_of=known)
        ranked=graph_retrieve(query,docs,graph,anchor,cutoff,known,client.embed,5) if neighbors else hybrid
        out[case]={"features":features(docs,neighbors,anchor),"has_graph":bool(neighbors),"hybrid":list(dict.fromkeys(r["service"] for r in hybrid)),"graph_hybrid":list(dict.fromkeys(r["service"] for r in ranked))}
        print("Routing evidence",case,flush=True)
    return out

def rr(ranks,truth):return 1/(ranks.index(truth)+1) if truth in ranks else 0.

def train(root):
    cases=collect(root/"train"/"blind")
    labels=json.loads((root/"train"/"labels"/"truth.json").read_text(encoding="utf8"))
    examples=[(r["features"],int(rr(r["graph_hybrid"],labels[c])>rr(r["hybrid"],labels[c]))) for c,r in cases.items() if r["has_graph"]]
    model=fit_router(examples);model["graph_wins"]=sum(y for _,y in examples);model["feature_schema"]="bias, reachable service fraction, anchor evidence fraction"
    return model

def assess(root,model):
    cases=collect(root/"holdout"/"blind")
    chosen={c:choose_route(model,r["features"],r["has_graph"]) for c,r in cases.items()}
    labels=json.loads((root/"holdout"/"labels"/"truth.json").read_text(encoding="utf8"))
    return {"cases":len(labels),"hybrid_mrr":sum(rr(cases[c]["hybrid"],t) for c,t in labels.items())/len(labels),"graph_mrr":sum(rr(cases[c]["graph_hybrid"],t) for c,t in labels.items())/len(labels),"router_mrr":sum(rr(cases[c][chosen[c]],t) for c,t in labels.items())/len(labels),"routes":chosen,"scope":"retrieval ranking, not LLM diagnosis; repetition-held-out evaluation"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("data/trace_eval"));p.add_argument("--out",type=Path,default=Path("runs/tagr-pilot.json"));a=p.parse_args()
    model=train(a.root);print("MODEL",json.dumps(model),flush=True)
    report={"model":model,"holdout":assess(a.root,model)}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8");print(json.dumps(report,indent=2))
