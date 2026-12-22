from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Change:
    bbox: tuple
    cell: Optional[str] = None

@dataclass(frozen=True)
class LayoutEdit:
    operation: str
    bbox: tuple
    cell: str = 'TOP'
    new_bbox: Optional[tuple] = None

def apply_edits(layout, layer, edits):
    """Apply supported box edits and return conservative changed regions."""
    import klayout.db as db
    changes=[]
    for edit in edits:
        cell=layout.cell(edit.cell)
        if cell is None: raise ValueError('unknown cell: '+edit.cell)
        shapes=cell.shapes(layer)
        if edit.operation in ('delete','move'):
            target=db.Box(*edit.bbox); removed=[]
            for shape in shapes.each():
                if shape.is_box() and shape.box == target: removed.append(shape)
            for shape in removed: shapes.erase(shape)
        if edit.operation in ('add','move'):
            box=edit.bbox if edit.operation=='add' else edit.new_bbox
            if box is None: raise ValueError('move requires new_bbox')
            shapes.insert(db.Box(*box))
        if edit.operation not in ('add','delete','move'): raise ValueError('unsupported edit: '+edit.operation)
        boxes=[edit.bbox] + ([edit.new_bbox] if edit.new_bbox else [])
        changes.append(Change((min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)),edit.cell))
    return changes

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
