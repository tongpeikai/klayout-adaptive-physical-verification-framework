"""Stable violation collections, ownership, and differential result reports."""
from dataclasses import dataclass,asdict
import json,csv

@dataclass(frozen=True)
class ResultKey:
    rule: str; layer: int; x: int; y: int; geometry: tuple

class ViolationSet:
    def __init__(self,violations=()): self._items=tuple(violations)
    def __iter__(self): return iter(self._items)
    def __len__(self): return len(self._items)
    def keys(self): return tuple(ResultKey(v.rule,v.layer,v.x,v.y,v.geometry) for v in self._items)
    def sorted(self): return tuple(sorted(self.keys(),key=lambda k:(k.rule,k.layer,k.x,k.y,k.geometry)))
    def union(self,other): return ViolationSet(self._items+tuple(other))
    def filter_bbox(self,bbox):
        x0,y0,x1,y1=bbox; return ViolationSet(v for v in self if x0<=v.x<=x1 and y0<=v.y<=y1)
    def remove_bbox(self,bbox):
        x0,y0,x1,y1=bbox; return ViolationSet(v for v in self if not (x0<=v.x<=x1 and y0<=v.y<=y1))
    def by_rule(self,rule): return ViolationSet(v for v in self if v.rule==rule)
    def by_layer(self,layer): return ViolationSet(v for v in self if v.layer==layer)
    def count_by_rule(self):
        counts={}
        for v in self: counts[v.rule]=counts.get(v.rule,0)+1
        return counts
    def count_by_layer(self):
        counts={}
        for v in self: counts[v.layer]=counts.get(v.layer,0)+1
        return counts
    def diff(self,other):
        left=set(self.keys()); right=set(other.keys()); return {'removed':left-right,'added':right-left,'equal':left==right}
    def owned(self,owner): return ViolationSet(v for v in self if owner(v.x,v.y)==owner)
    def deduplicate(self,quantum=1):
        from .violations import deduplicate
        return ViolationSet(deduplicate(self._items,quantum))
    def to_json(self,path):
        with open(path,'w') as stream: json.dump([asdict(v) for v in self],stream,indent=2)
    def to_csv(self,path):
        with open(path,'w',newline='') as stream:
            writer=csv.writer(stream); writer.writerow(['rule','layer','x','y','detail','geometry'])
            for v in self: writer.writerow([v.rule,v.layer,v.x,v.y,v.detail,v.geometry])
    def empty(self): return not self._items
    def first(self): return self._items[0] if self._items else None
    def last(self): return self._items[-1] if self._items else None
    def rules(self): return tuple(sorted({v.rule for v in self}))
    def layers(self): return tuple(sorted({v.layer for v in self}))
    def bounds(self):
        boxes=[v.geometry for v in self if v.geometry]
        return None if not boxes else (min(x[0] for x in boxes),min(x[1] for x in boxes),max(x[2] for x in boxes),max(x[3] for x in boxes))
    def stable_json(self): return json.dumps([asdict(v) for v in self],sort_keys=True,separators=(',',':'))
    def copy(self): return ViolationSet(self._items)
    def replace_region(self,bbox,replacement): return self.remove_bbox(bbox).union(replacement)
    def partition(self,owner): return self.owned(owner)
    def serialize(self): return [asdict(v) for v in self]
    def total_area(self): return sum(max(0,(v.geometry[2]-v.geometry[0])*(v.geometry[3]-v.geometry[1])) for v in self if v.geometry)
    def same_rules(self,other): return self.rules()==other.rules()
    def same_layers(self,other): return self.layers()==other.layers()
    def map(self,fn): return ViolationSet(fn(v) for v in self)
    def valid(self): return all(v.rule and v.layer>=0 for v in self)
    def max_layer(self): return max((v.layer for v in self),default=-1)
    def min_layer(self): return min((v.layer for v in self),default=-1)

class DifferentialReport:
    def __init__(self,reference,candidate): self.reference=ViolationSet(reference); self.candidate=ViolationSet(candidate); self.result=self.reference.diff(self.candidate)
    @property
    def equal(self): return self.result['equal']
    def summary(self): return {'equal':self.equal,'reference_count':len(self.reference),'candidate_count':len(self.candidate),'removed':len(self.result['removed']),'added':len(self.result['added'])}
    def missing(self): return tuple(self.result['removed'])
    def extra(self): return tuple(self.result['added'])
    def require_equal(self):
        if not self.equal: raise AssertionError(self.summary())
        return True
    def to_dict(self): return self.summary()|{'missing':list(self.missing()),'extra':list(self.extra())}
