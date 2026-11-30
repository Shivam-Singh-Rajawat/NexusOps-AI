"""Deterministic median/MAD shift baseline; scores are not probabilities."""
import math
from statistics import median

def _number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (ValueError, TypeError):
        return None

def rank_metrics(rows, cutoff):
    cutoff = _number(cutoff)
    if cutoff is None:
        raise ValueError("Invalid cutoff")
    before, after = [], []
    for row in rows:
        t = _number(row.get("time"))
        if t is not None:
            (before if t < cutoff else after).append(row)
    if len(before) < 3 or len(after) < 3:
        raise ValueError("Need at least three observations before and after cutoff")
    metrics = sorted({key for row in before + after for key in row if key != "time"})
    ranked = []
    for metric in metrics:
        a = [v for r in before if (v := _number(r.get(metric))) is not None]
        b = [v for r in after if (v := _number(r.get(metric))) is not None]
        if min(len(a), len(b)) < 3:
            continue
        center = median(a)
        scale = max(1.4826 * median(abs(v-center) for v in a), abs(center)*0.01, 1e-9)
        shift = abs(median(b)-center)
        score = min(shift/scale, 1e6)
        ranked.append({"metric": metric, "service": metric.split("_", 1)[0],
                       "score": score, "before_median": center, "after_median": median(b),
                       "before_n": len(a), "after_n": len(b)})
    return sorted(ranked, key=lambda x: (-x["score"], x["metric"]))

def service_ranks(ranked):
    return list(dict.fromkeys(x["service"] for x in ranked if x["score"] > 0))

def evaluate(predictions, labels):
    if not labels:
        raise ValueError("No labeled evaluation cases")
    ranks = []
    for case, truth in labels.items():
        result = list(dict.fromkeys(predictions.get(case, [])))
        ranks.append(result.index(truth)+1 if truth in result else 0)
    n = len(ranks)
    return {"cases": n, "hit@1": sum(r == 1 for r in ranks)/n,
            "hit@3": sum(0 < r <= 3 for r in ranks)/n,
            "mrr": sum(1/r for r in ranks if r)/n}

