"""Initial rule-based TAGR routing baseline, not a trained model."""
from .graph_retrieval import graph_retrieve
from .retrieval import hybrid_search

def adaptive_retrieve(query,documents,graph,anchor,at,known_at,embed,k=5):
    if not any(d["observed_at"]<=known_at for d in documents):
        return {"route":"abstain","evidence":[],"reason":"No evidence observed by cutoff"}
    if graph.neighbors(anchor,at,known_at,3):
        return {"route":"graph_hybrid","evidence":graph_retrieve(query,documents,graph,anchor,at,known_at,embed,k),"reason":"Time-valid dependency paths are available"}
    return {"route":"hybrid","evidence":hybrid_search(query,documents,embed,k,as_of=known_at),"reason":"No time-valid dependency paths; use text retrieval"}

