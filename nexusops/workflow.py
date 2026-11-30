"""Bounded read-only LangGraph investigation workflow."""
from typing import TypedDict
from .baseline import rank_metrics
from .retrieval import hybrid_search, validate_diagnosis

class IncidentState(TypedDict, total=False):
    rows: list
    cutoff: float
    services: list
    evidence: list
    selected: list
    answer: dict
    diagnosis: dict
    trace: list

def build_workflow(client):
    from langgraph.graph import StateGraph, START, END
    def telemetry(state):
        ranks=rank_metrics(state["rows"],state["cutoff"])
        observed=max(float(r["time"]) for r in state["rows"])
        evidence=[{"id":f"metric-{i:03}","text":f"{r['metric']}: median before {r['before_median']:.4g}, after {r['after_median']:.4g}, robust shift {r['score']:.4g}","observed_at":observed,"service":r["service"]} for i,r in enumerate(ranks[:20],1) if r["score"]>0]
        return {"services":sorted({r["service"] for r in ranks}),"evidence":evidence,"trace":["telemetry"]}
    def retrieve(state):
        return {"selected":hybrid_search("abnormal service latency CPU memory errors",state["evidence"],client.embed,5),
                "trace":state["trace"]+["retrieve"]}
    def diagnose(state):
        return {"answer":client.diagnose(state["selected"],state["services"]),"trace":state["trace"]+["diagnose"]}
    def verify(state):
        return {"diagnosis":validate_diagnosis(state.get("answer",{}),state.get("selected",[]),state["services"]),
                "trace":state["trace"]+["verify"]}
    graph=StateGraph(IncidentState)
    for name,fn in [("telemetry",telemetry),("retrieve",retrieve),("diagnose",diagnose),("verify",verify)]:
        graph.add_node(name,fn)
    graph.add_edge(START,"telemetry")
    graph.add_conditional_edges("telemetry",lambda s:"retrieve" if s["evidence"] else "verify",{"retrieve":"retrieve","verify":"verify"})
    graph.add_edge("retrieve","diagnose")
    graph.add_edge("diagnose","verify")
    graph.add_edge("verify",END)
    return graph.compile()

