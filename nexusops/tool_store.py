"""Allowlisted read-only telemetry access; no arbitrary filesystem paths."""
import csv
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

    def rank(self, case_id, limit=5):
        if case_id not in self.manifest:
            raise ValueError("Case not authorized")
        if not isinstance(limit,int) or not 1<=limit<=20:
            raise ValueError("Limit must be between 1 and 20")
        path=(self.root/(case_id+".csv")).resolve()
        if path.parent!=self.root or path.name!=case_id+".csv":
            raise ValueError("Path outside authorized case scope")
        with path.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        return rank_metrics(rows,self.manifest[case_id])[:limit]

