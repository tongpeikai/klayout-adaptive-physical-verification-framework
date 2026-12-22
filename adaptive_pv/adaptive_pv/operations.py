"""Geometry snapshots and edit planning for incremental verification."""
from dataclasses import dataclass,field
from collections import defaultdict
import hashlib,json

@dataclass(frozen=True)
class GeometryKey:
    cell: str; layer: int; shape: str; bbox: tuple; properties: tuple=()
    def digest(self): return hashlib.sha256(repr(self).encode()).hexdigest()

@dataclass
class GeometrySnapshot:
    version: int; objects: dict=field(default_factory=dict); cells: dict=field(default_factory=dict)
    def clone(self): return GeometrySnapshot(self.version,dict(self.objects),dict(self.cells))
    def keys(self): return tuple(sorted(self.objects))
    def layer_keys(self,layer): return tuple(k for k in self.objects if k.layer==layer)
    def cell_keys(self,cell): return tuple(k for k in self.objects if k.cell==cell)
    def digest(self): return hashlib.sha256(repr(sorted((k.digest(),v) for k,v in self.objects.items())).encode()).hexdigest()
    def memory_estimate(self): return sum(len(repr(k))+len(repr(v)) for k,v in self.objects.items())

class GeometrySnapshotBuilder:
    def __init__(self,layout): self.layout=layout
    def build(self,version=0):
        snapshot=GeometrySnapshot(version)
        for cell in self.layout.each_cell():
            snapshot.cells[cell.name]=cell.bbox()
            for layer in self.layout.layer_indices():
                for index,shape in enumerate(cell.shapes(layer).each()):
                    kind='box' if shape.is_box() else 'polygon' if shape.is_polygon() else 'other'; key=GeometryKey(cell.name,layer,kind,(shape.bbox().left,shape.bbox().bottom,shape.bbox().right,shape.bbox().top),(index,)); snapshot.objects[key]=shape.bbox().area()
        return snapshot

@dataclass(frozen=True)
class ChangeSet:
    added: tuple=(); removed: tuple=(); modified: tuple=(); version_before: int=0; version_after: int=0
    @property
    def changed(self): return self.added+self.removed+self.modified
    def bbox(self):
        boxes=[k.bbox for k in self.changed]
        return None if not boxes else (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    def cells(self): return sorted({k.cell for k in self.changed})
    def layers(self): return sorted({k.layer for k in self.changed})
    def empty(self): return not self.changed

def diff_snapshots(old,new):
    old_keys=set(old.objects); new_keys=set(new.objects); common=old_keys&new_keys
    modified=tuple(k for k in common if old.objects[k]!=new.objects[k])
    return ChangeSet(tuple(new_keys-old_keys),tuple(old_keys-new_keys),modified,old.version,new.version)

class EditPlanner:
    def __init__(self,halo=0): self.halo=halo
    def regions(self,changeset):
        if changeset.empty(): return []
        result=[]
        for key in changeset.changed:
            x0,y0,x1,y1=key.bbox; result.append((x0-self.halo,y0-self.halo,x1+self.halo,y1+self.halo,key.cell,key.layer))
        return self.merge_regions(result)
    def merge_regions(self,regions):
        pending=list(regions); merged=[]
        while pending:
            current=pending.pop(); changed=True
            while changed:
                changed=False
                rest=[]
                for other in pending:
                    if current[0]<=other[2] and other[0]<=current[2] and current[1]<=other[3] and other[1]<=current[3]:
                        current=(min(current[0],other[0]),min(current[1],other[1]),max(current[2],other[2]),max(current[3],other[3]),current[4],current[5]); changed=True
                    else: rest.append(other)
                pending=rest
            merged.append(current)
        return sorted(merged,key=lambda r:(r[1],r[0],r[4],r[5]))
    def area_fraction(self,regions,bbox):
        total=max(1,(bbox[2]-bbox[0])*(bbox[3]-bbox[1])); covered=0
        for x0,y0,x1,y1,*_ in regions: covered+=max(0,min(x1,bbox[2])-max(x0,bbox[0]))*max(0,min(y1,bbox[3])-max(y0,bbox[1]))
        return min(1,covered/total)

class VersionLedger:
    def __init__(self): self.version=0; self.history=[]
    def next(self,reason='edit'): self.version+=1; self.history.append((self.version,reason)); return self.version
    def invalidate(self,keys): self.history.append((self.version,'invalidate:'+','.join(sorted(map(str,keys)))))
    def snapshot(self): return {'version':self.version,'history':list(self.history)}
    def current(self): return self.version
    def changed_since(self,version): return [item for item in self.history if item[0]>version]
    def rollback_marker(self,version):
        if version<0 or version>self.version: raise ValueError(version)
        self.version=version; self.history=[item for item in self.history if item[0]<=version]
    def valid(self): return self.version>=0 and all(item[0]>0 for item in self.history)

class OperationPlanner:
    def __init__(self,layout): self.layout=layout
    def plan_add(self,cell,layer,bbox): return {'operation':'add','cell':cell,'layer':layer,'bbox':tuple(bbox)}
    def plan_delete(self,cell,layer,bbox): return {'operation':'delete','cell':cell,'layer':layer,'bbox':tuple(bbox)}
    def plan_move(self,cell,layer,before,after): return {'operation':'move','cell':cell,'layer':layer,'before':tuple(before),'after':tuple(after)}
    def validate(self,plan):
        if self.layout.cell(plan['cell']) is None: return False
        if plan['operation'] not in {'add','delete','move'}: return False
        return plan['layer'] in self.layout.layer_indices()
    def normalize(self,plans): return tuple(plan for plan in plans if self.validate(plan))
    def affected_bbox(self,plans):
        boxes=[]
        for plan in plans: boxes.extend([plan.get('bbox'),plan.get('before'),plan.get('after')])
        boxes=[box for box in boxes if box]; return None if not boxes else (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    def group_by_cell(self,plans):
        result={}
        for plan in plans: result.setdefault(plan['cell'],[]).append(plan)
        return result
    def group_by_layer(self,plans):
        result={}
        for plan in plans: result.setdefault(plan['layer'],[]).append(plan)
        return result
    def count(self,plans,operation=None): return sum(1 for plan in plans if operation is None or plan['operation']==operation)
    def valid_operations(self,plans): return tuple(plan for plan in plans if self.validate(plan))
    def invalid_operations(self,plans): return tuple(plan for plan in plans if not self.validate(plan))
    def has_conflict(self,plans): return len(self.valid_operations(plans))!=len({(p['cell'],p['layer'],p.get('bbox'),p.get('before')) for p in plans})
    def plan_summary(self,plans): return {'count':len(plans),'add':self.count(plans,'add'),'delete':self.count(plans,'delete'),'move':self.count(plans,'move'),'bbox':self.affected_bbox(plans)}
