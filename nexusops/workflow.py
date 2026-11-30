"""Bounded read-only LangGraph investigation workflow."""
from typing import TypedDict
from .baseline import rank_metrics
from .retrieval import validate_diagnosis
from .tagr import adaptive_retrieve
from .temporal_graph import TemporalGraph

class IncidentState(TypedDict,total=False):
    rows:list
    ranks:list
    cutoff:float
    observed_at:float
    services:list
    evidence:list
    selected:list
    answer:dict
    diagnosis:dict
    trace:list
    route:str
    route_reason:str

def build_workflow(client,graph=None,verifier=None,router=None):
    check=verifier or validate_diagnosis
    from langgraph.graph import StateGraph, START, END
    topology=graph if graph is not None else TemporalGraph([])
    def telemetry(state):
        ranks=state["ranks"] if "ranks" in state else rank_metrics(state["rows"],state["cutoff"])
        observed=state["observed_at"] if "observed_at" in state else max(float(r["time"]) for r in state["rows"])
        evidence=[{"id":f"metric-{i:03}","text":f"{r['metric']}: median before {r['before_median']:.4g}, after {r['after_median']:.4g}, robust shift {r['score']:.4g}","observed_at":observed,"service":r["service"],"anomaly_score":r["score"]} for i,r in enumerate(ranks[:20],1) if r["score"]>0]
        return {"services":sorted({r["service"] for r in ranks}),"evidence":evidence,"trace":["telemetry"],"route":"abstain","observed_at":observed}
    def retrieve(state):
        result=adaptive_retrieve("abnormal service latency CPU memory errors",state["evidence"],topology,state["evidence"][0]["service"],state["cutoff"],state["observed_at"],client.embed,5,router=router)
        selected=list(result["evidence"])
        # Preserve the strongest numerical signal even if semantic retrieval misses it.
        anchor=state["evidence"][0]
        if all(r["id"]!=anchor["id"] for r in selected):
            selected=[anchor,*selected[:4]]
        selected.sort(key=lambda r:(-r["anomaly_score"],r["id"]))
        return {"selected":selected,"route":result["route"],"route_reason":result["reason"],"trace":state["trace"]+["retrieve"]}
    def diagnose(state):
        return {"answer":client.diagnose(state["selected"],state["services"]),"trace":state["trace"]+["diagnose"]}
    def verify(state):
        return {"diagnosis":check(state.get("answer",{}),state.get("selected",[]),state["services"]),"trace":state["trace"]+["verify"]}
    flow=StateGraph(IncidentState)
    for name,fn in [("telemetry",telemetry),("retrieve",retrieve),("diagnose",diagnose),("verify",verify)]:
        flow.add_node(name,fn)
    flow.add_edge(START,"telemetry")
    flow.add_conditional_edges("telemetry",lambda s:"retrieve" if s["evidence"] else "verify",{"retrieve":"retrieve","verify":"verify"})
    flow.add_edge("retrieve","diagnose")
    flow.add_edge("diagnose","verify")
    flow.add_edge("verify",END)
    return flow.compile()
