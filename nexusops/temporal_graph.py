"""In-memory directed, time-valid, observation-aware service dependency graph."""
from collections import deque, defaultdict

class TemporalGraph:
    def __init__(self, edges):
        self.edges=[]
        for e in edges:
            if e["valid_to"] is not None and e["valid_to"]<=e["valid_from"]:
                raise ValueError("Invalid validity interval")
            self.edges.append(dict(e))

    def neighbors(self, node, at, known_at, hops=1, bidirectional=False):
        if not isinstance(hops,int) or not 0<=hops<=8:
            raise ValueError("hops must be between 0 and 8")
        adjacency=defaultdict(set)
        for e in self.edges:
            if e["observed_at"]<=known_at and e["valid_from"]<=at and (e["valid_to"] is None or at<e["valid_to"]):
                adjacency[e["source"]].add(e["target"])
                if bidirectional:adjacency[e["target"]].add(e["source"])
        found={node:0}
        queue=deque([node])
        while queue:
            src=queue.popleft()
            if found[src]>=hops:
                continue
            for target in sorted(adjacency[src]):
                if target not in found:
                    found[target]=found[src]+1
                    queue.append(target)
        del found[node]
        return found

