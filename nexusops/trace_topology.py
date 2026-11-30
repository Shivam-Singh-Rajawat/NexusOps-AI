"""Build conservative, trace-observed dependency snapshots at injection cutoff."""
import math
from collections import defaultdict

def edges_at_cutoff(rows,cutoff,window=600):
    if not math.isfinite(cutoff) or window<=0:raise ValueError("Invalid trace window")
    spans={}
    for r in rows:
        try:
            t=float(r["startTimeMillis"])/1000
            trace,span,service=r["traceID"],r["spanID"],r["serviceName"]
            if not all(isinstance(v,str) and v for v in (trace,span,service)) or not cutoff-window<=t<cutoff:continue
            key=(trace,span)
            item=(service,t,r.get("parentSpanID"))
            if key in spans and spans[key]!=item:raise ValueError("Conflicting span identity")
            spans[key]=item
        except (KeyError,TypeError):continue
    grouped=defaultdict(list)
    for (trace,span),(target,t,parent) in spans.items():
        if not isinstance(parent,str) or not parent:continue
        p=spans.get((trace,parent))
        if p and p[0]!=target and p[1]<=t:
            grouped[(p[0],target)].append(t)
    return [{"source":a,"target":b,"valid_from":cutoff,"valid_to":cutoff+1,"observed_at":max(times),"count":len(times)} for (a,b),times in sorted(grouped.items())]
