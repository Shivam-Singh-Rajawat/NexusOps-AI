"""Time-filtered BM25 and dense vector retrieval, fused by reciprocal rank."""
import math
import re
from collections import Counter

def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def bm25(query, texts):
    corpus=[Counter(tokens(t)) for t in texts]
    n=len(corpus)
    avg=sum(sum(c.values()) for c in corpus)/n or 1
    result=[]
    for c in corpus:
        score=0.
        for term in set(tokens(query)):
            df=sum(term in x for x in corpus)
            idf=math.log(1+(n-df+.5)/(df+.5))
            tf=c[term]
            score+=idf*tf*2.2/(tf+1.2*(.25+.75*sum(c.values())/avg))
        result.append(score)
    return result

def cosine(a,b):
    if len(a)!=len(b) or not a:
        raise ValueError("Invalid embedding dimensions")
    den=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
    return sum(x*y for x,y in zip(a,b))/den if den else 0.

def hybrid_search(query, documents, embed, k=5, as_of=None):
    if k<1:
        raise ValueError("k must be positive")
    docs=[d for d in documents if as_of is None or d["observed_at"]<=as_of]
    if not docs:
        return []
    if len({d["id"] for d in docs})!=len(docs):
        raise ValueError("Duplicate evidence IDs")
    texts=[d["text"] for d in docs]
    vectors=embed([query]+texts)
    if len(vectors)!=len(docs)+1:
        raise ValueError("Embedding count mismatch")
    dense=[cosine(vectors[0],v) for v in vectors[1:]]
    sparse=bm25(query,texts)
    def ranks(scores):
        return {i:r for r,i in enumerate(sorted(range(len(docs)),key=lambda i:(-scores[i],docs[i]["id"])),1)}
    dr,sr=ranks(dense),ranks(sparse)
    scored=[dict(d,score=1/(60+dr[i])+1/(60+sr[i]),dense_score=dense[i],bm25_score=sparse[i]) for i,d in enumerate(docs)]
    return sorted(scored,key=lambda x:(-x["score"],x["id"]))[:k]

def validate_diagnosis(answer, evidence, services):
    def abstain(reason):
        return {"status":"abstain","reason":reason,"evidence_ids":[]}
    if not isinstance(answer,dict) or answer.get("status")!="hypothesis":
        return abstain("No supported hypothesis")
    ids=answer.get("evidence_ids")
    allowed={e["id"] for e in evidence}
    if not isinstance(ids,list) or not ids or not all(isinstance(i,str) and i in allowed for i in ids):
        return abstain("Missing or unknown evidence IDs")
    if answer.get("service") not in services:
        return abstain("Unknown service")
    cited=[e for e in evidence if e["id"] in ids]
    if any("service" in e for e in cited) and not any(e.get("service")==answer["service"] for e in cited):
        return abstain("No cited evidence for proposed service")
    reason=answer.get("reason")
    if not isinstance(reason,str) or not reason.strip():
        return abstain("Missing explanation")
    return {"status":"hypothesis","service":answer["service"],"reason":reason,
            "evidence_ids":list(dict.fromkeys(ids)), "verification":"citation existence only; not causal proof"}

