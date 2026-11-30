"""Allowlisted read-only telemetry access; no arbitrary filesystem paths."""
import csv
import math
import json
import re
from pathlib import Path
from .baseline import rank_metrics

class TelemetryStore:
    def __init__(self, root):
        self.root=Path(root).resolve()
        self.manifest={}
        for entry in json.loads((self.root/"manifest.json").read_text(encoding="utf-8")):
            ident=entry["id"]
            if not re.fullmatch(r"case-[0-9]{3,}",ident) or ident in self.manifest:
                raise ValueError("Invalid manifest")
            self.manifest[ident]=entry["cutoff"]

    def cases(self):
        return sorted(self.manifest)

    def _rows(self, case_id):
        if case_id not in self.manifest:
            raise ValueError("Case not authorized")
        path=(self.root/(case_id+".csv")).resolve()
        if path.parent!=self.root or path.name!=case_id+".csv":
            raise ValueError("Path outside authorized case scope")
        with path.open(encoding="utf-8-sig",newline="") as f:
            return list(csv.DictReader(f))
    def rank(self, case_id, limit=5):
        if not isinstance(limit,int) or not 1<=limit<=20:
            raise ValueError("Limit must be between 1 and 20")
        return rank_metrics(self._rows(case_id),self.manifest[case_id])[:limit]

    def preview(self,case_id):
        rows=self._rows(case_id)
        cutoff=self.manifest[case_id]
        ranked=rank_metrics(rows,cutoff)[:10]
        series=[]
        for metric in ranked:
            points=[]
            for row in rows:
                try:
                    t,v=float(row["time"]),float(row[metric["metric"]])
                    if math.isfinite(t) and math.isfinite(v):
                        points.append([t,v])
                except (ValueError,TypeError,KeyError):
                    continue
            points.sort()
            if len(points)>240:
                points=[points[round(i*(len(points)-1)/239)] for i in range(240)]
            series.append(dict(metric,points=points))
        return {"case_id":case_id,"cutoff":cutoff,"samples":len(rows),"series":series}
