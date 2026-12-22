from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Change:
    bbox: tuple
    cell: Optional[str] = None

class IncrementalVerifier:
    """Conservative affected-region policy.

    Without a complete dependency graph, ``safe_region`` returns ``None`` and
    callers must use the full-layout verifier. This preserves correctness.
    """
    def __init__(self, rule_halo=0): self.rule_halo = rule_halo
    def affected_region(self, changes, dependency_graph=None):
        if dependency_graph is None: return None
        if not changes: return []
        out=[]
        for x0,y0,x1,y1 in (c.bbox for c in changes):
            out.append((x0-self.rule_halo,y0-self.rule_halo,x1+self.rule_halo,y1+self.rule_halo))
        return out
    def requires_full_check(self, changes, dependency_graph=None):
        return self.affected_region(changes, dependency_graph) is None
    def checked_regions(self, changes, dependency_graph):
        regions=self.affected_region(changes, dependency_graph)
        if regions is None: return None
        if not regions: return []
        x0=min(r[0] for r in regions); y0=min(r[1] for r in regions)
        x1=max(r[2] for r in regions); y1=max(r[3] for r in regions)
        return [(x0,y0,x1,y1)]
    def verify(self, verifier, layout, layer, changes, previous=None, dependency_graph=None):
        """Update a result set from current geometry, conservatively.

        ``previous`` is replaced inside the affected halo. If dependency data
        is absent, the complete native verification is returned instead.
        """
        regions=self.checked_regions(changes, dependency_graph)
        if regions is None or previous is None:
            return verifier.verify(layout, layer), True
        affected=regions[0] if regions else None
        current=[] if affected is None else verifier.verify_region(layout, layer, affected)
        if affected is None: return list(previous), False
        x0,y0,x1,y1=affected
        kept=[v for v in previous if not (x0 <= v.x <= x1 and y0 <= v.y <= y1)]
        return kept+current, False
