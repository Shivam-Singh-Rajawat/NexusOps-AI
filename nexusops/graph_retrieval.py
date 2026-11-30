"""Graph-aware hybrid evidence retrieval. Initial heuristic, not learned TAGR."""
from .retrieval import hybrid_search

def graph_retrieve(query, documents, graph, anchor, at, known_at, embed, k=5):
    if k<1:
        raise ValueError("k must be positive")
    distances=graph.neighbors(anchor,at,known_at,3,bidirectional=True)
    candidates=hybrid_search(query,documents,embed,k=max(1,len(documents)),as_of=known_at)
    for row in candidates:
        distance=0 if row.get("service")==anchor else distances.get(row.get("service"))
        row["distance"]=distance
        row["graph_score"]=0.0 if distance is None else 1/(1+distance)
        row["combined_score"]=row["score"]+0.01*row["graph_score"]
    return sorted(candidates,key=lambda x:(-x["combined_score"],x["id"]))[:k]

