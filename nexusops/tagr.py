"""Initial rule-based TAGR routing baseline, not a trained model."""
from .graph_retrieval import graph_retrieve
from .retrieval import hybrid_search

def adaptive_retrieve(query,documents,graph,anchor,at,known_at,embed,k=5,router=None):
    if not any(d["observed_at"]<=known_at for d in documents):
        return {"route":"abstain","evidence":[],"reason":"No evidence observed by cutoff"}
    neighbors=graph.neighbors(anchor,at,known_at,3,bidirectional=True)
    if router is not None:
        from .learned_tagr import choose_route,features
        eligible=[d for d in documents if d["observed_at"]<=known_at]
        route=choose_route(router,features(eligible,neighbors,anchor),bool(neighbors))
        evidence=graph_retrieve(query,documents,graph,anchor,at,known_at,embed,k) if route=="graph_hybrid" else hybrid_search(query,documents,embed,k,as_of=known_at)
        return {"route":route,"evidence":evidence,"reason":"Pilot router: "+router["kind"]}
    if neighbors:
        return {"route":"graph_hybrid","evidence":graph_retrieve(query,documents,graph,anchor,at,known_at,embed,k),"reason":"Time-valid dependency paths are available"}
    return {"route":"hybrid","evidence":hybrid_search(query,documents,embed,k,as_of=known_at),"reason":"No time-valid dependency paths; use text retrieval"}

