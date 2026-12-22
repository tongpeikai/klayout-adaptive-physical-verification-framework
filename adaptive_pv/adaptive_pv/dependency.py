"""Conservative hierarchical dependency tracking in DBU coordinates."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Dependency:
    parent: str
    child: str
    bbox: tuple

class HierarchyDependencies:
    def __init__(self, dependencies):
        self.dependencies = tuple(dependencies)
        self.parents = {}
        for d in self.dependencies: self.parents.setdefault(d.child, []).append(d)

    @classmethod
    def from_layout(cls, layout):
        import klayout.db as db
        out=[]
        for parent in layout.each_cell():
            for inst in parent.each_inst():
                child=layout.cell(inst.cell_index)
                b=child.bbox()
                corners=[inst.trans * p for p in (db.Point(b.left,b.bottom),db.Point(b.left,b.top),db.Point(b.right,b.bottom),db.Point(b.right,b.top))]
                xs=[p.x for p in corners]; ys=[p.y for p in corners]
                out.append(Dependency(parent.name,child.name,(min(xs),min(ys),max(xs),max(ys))))
        return cls(out)

    def affected_bbox(self, cell, bbox, halo=0):
        x0,y0,x1,y1=bbox; pending=[(cell,x0,y0,x1,y1)]; seen=set(); result=[]
        while pending:
            name,a,b,c,d=pending.pop(); key=(name,a,b,c,d)
            if key in seen: continue
            seen.add(key); result.append((a-halo,b-halo,c+halo,d+halo))
            for dep in self.parents.get(name, ()):
                dx0,dy0,dx1,dy1=dep.bbox
                pending.append((dep.parent, min(a,dx0),min(b,dy0),max(c,dx1),max(d,dy1)))
        if not result: return None
        return (min(x[0] for x in result),min(x[1] for x in result),max(x[2] for x in result),max(x[3] for x in result))
    def affected_cells(self, cells):
        result=set(cells); pending=list(cells)
        while pending:
            current=pending.pop()
            for dependency in self.parents.get(current,()):
                if dependency.parent not in result: result.add(dependency.parent); pending.append(dependency.parent)
        return sorted(result)
    def children_of(self,cell): return sorted({d.child for d in self.dependencies if d.parent==cell})
    def parents_of(self,cell): return sorted({d.parent for d in self.parents.get(cell,())})
    def validate(self): return all(d.parent!=d.child for d in self.dependencies)
    def snapshot(self): return [{'parent':d.parent,'child':d.child,'bbox':d.bbox} for d in self.dependencies]
    def edge_count(self): return len(self.dependencies)
    def cells(self): return sorted({d.parent for d in self.dependencies}|{d.child for d in self.dependencies})
    def roots(self): return sorted(set(d.parent for d in self.dependencies)-set(d.child for d in self.dependencies))
    def leaves(self): return sorted(set(d.child for d in self.dependencies)-set(d.parent for d in self.dependencies))
    def bounds_for(self,cell): return [d.bbox for d in self.dependencies if d.child==cell or d.parent==cell]
    def has_path(self,source,target):
        seen=set(); stack=[source]
        while stack:
            name=stack.pop()
            if name==target: return True
            if name in seen: continue
            seen.add(name); stack.extend(self.children_of(name))
        return False
    def transitive_parent_count(self,cell): return len(self.affected_cells([cell]))-1
    def dependency_depth(self,cell):
        if not self.parents_of(cell): return 0
        return 1+max(self.dependency_depth(parent) for parent in self.parents_of(cell))
    def depth_map(self): return {cell:self.dependency_depth(cell) for cell in self.cells()}
