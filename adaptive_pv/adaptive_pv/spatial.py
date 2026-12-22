"""Deterministic spatial indexing and density-driven quadtree partitioning."""
from dataclasses import dataclass, field
from typing import Iterable, Optional

@dataclass(frozen=True)
class Rect:
    x0: int; y0: int; x1: int; y1: int
    def __post_init__(self):
        if self.x1 < self.x0 or self.y1 < self.y0: raise ValueError('invalid rectangle')
    @property
    def area(self): return max(0,self.x1-self.x0)*max(0,self.y1-self.y0)
    def intersects(self, other): return not (self.x1 < other.x0 or other.x1 < self.x0 or self.y1 < other.y0 or other.y1 < self.y0)
    def contains(self, x, y): return self.x0 <= x < self.x1 and self.y0 <= y < self.y1
    def expand(self, halo): return Rect(self.x0-halo,self.y0-halo,self.x1+halo,self.y1+halo)
    def intersection(self, other):
        if not self.intersects(other): return None
        return Rect(max(self.x0,other.x0),max(self.y0,other.y0),min(self.x1,other.x1),min(self.y1,other.y1))

@dataclass(frozen=True)
class IndexedObject:
    key: str; bbox: Rect; layer: int = 0; payload: object = None

class SpatialIndex:
    def __init__(self, bbox, bucket=32, depth=0, max_depth=12):
        self.bbox=bbox if isinstance(bbox,Rect) else Rect(*bbox); self.bucket=bucket; self.depth=depth; self.max_depth=max_depth
        self.objects=[]; self.children=None
    def _split(self):
        if self.children or self.depth>=self.max_depth: return
        mx=(self.bbox.x0+self.bbox.x1)//2; my=(self.bbox.y0+self.bbox.y1)//2
        if mx<=self.bbox.x0 or my<=self.bbox.y0: return
        self.children=(SpatialIndex(Rect(self.bbox.x0,self.bbox.y0,mx,my),self.bucket,self.depth+1,self.max_depth),SpatialIndex(Rect(mx,self.bbox.y0,self.bbox.x1,my),self.bucket,self.depth+1,self.max_depth),SpatialIndex(Rect(self.bbox.x0,my,mx,self.bbox.y1),self.bucket,self.depth+1,self.max_depth),SpatialIndex(Rect(mx,my,self.bbox.x1,self.bbox.y1),self.bucket,self.depth+1,self.max_depth))
    def insert(self, obj):
        if not self.bbox.intersects(obj.bbox): return False
        if self.children:
            placed=False
            for child in self.children:
                if child.bbox.x0<=obj.bbox.x0 and child.bbox.y0<=obj.bbox.y0 and child.bbox.x1>=obj.bbox.x1 and child.bbox.y1>=obj.bbox.y1:
                    child.insert(obj); placed=True; break
            if placed: return True
        self.objects.append(obj)
        if len(self.objects)>self.bucket and self.depth<self.max_depth:
            self._split()
            if self.children:
                retained=[]
                for item in self.objects:
                    moved=False
                    for child in self.children:
                        if child.bbox.x0<=item.bbox.x0 and child.bbox.y0<=item.bbox.y0 and child.bbox.x1>=item.bbox.x1 and child.bbox.y1>=item.bbox.y1:
                            child.insert(item); moved=True; break
                    if not moved: retained.append(item)
                self.objects=retained
        return True
    def query(self, area, layer=None):
        area=area if isinstance(area,Rect) else Rect(*area); result=[]
        if not self.bbox.intersects(area): return result
        result.extend(o for o in self.objects if (layer is None or o.layer==layer) and o.bbox.intersects(area))
        if self.children:
            for child in self.children: result.extend(child.query(area,layer))
        return result
    def remove(self,key):
        before=len(self.objects); self.objects=[o for o in self.objects if o.key!=key]
        removed=before-len(self.objects)
        if self.children:
            for child in self.children: removed+=child.remove(key)
        return removed
    def density(self):
        return len(self.query(self.bbox))/max(1,self.bbox.area)
    def nodes(self):
        yield self
        if self.children:
            for child in self.children: yield from child.nodes()
    def count(self): return len(self.query(self.bbox))
    def depth_histogram(self):
        histogram={}
        for node in self.nodes(): histogram[node.depth]=histogram.get(node.depth,0)+1
        return histogram
    def nearest(self,x,y,layer=None):
        candidates=self.query(self.bbox,layer)
        if not candidates: return None
        return min(candidates,key=lambda o:(abs((o.bbox.x0+o.bbox.x1)//2-x)+abs((o.bbox.y0+o.bbox.y1)//2-y),o.key))
    def update(self,key,bbox,layer=None,payload=None):
        old=self.query(self.bbox); target=next((o for o in old if o.key==key),None)
        if target is None: return False
        self.remove(key); return self.insert(IndexedObject(key,bbox, target.layer if layer is None else layer, target.payload if payload is None else payload))
    def objects(self): return tuple(self.query(self.bbox))

class DensityPartitioner:
    def __init__(self, target_load=64, min_size=16, max_depth=8, halo=0):
        if target_load<1 or min_size<1 or max_depth<0: raise ValueError('invalid partition limits')
        self.target_load=target_load; self.min_size=min_size; self.max_depth=max_depth; self.halo=halo
    def partition(self,bbox,objects: Iterable[IndexedObject]):
        root=SpatialIndex(bbox,bucket=self.target_load, max_depth=self.max_depth)
        for obj in objects: root.insert(obj)
        leaves=[]
        def visit(node):
            if node.children and len(node.objects)==0:
                for child in node.children: visit(child)
            else:
                leaves.append(node.bbox)
        visit(root)
        leaves.sort(key=lambda r:(r.y0,r.x0,r.y1,r.x1))
        return [(i,core,core.expand(self.halo)) for i,core in enumerate(leaves)]
    def owner(self,x,y,tiles):
        hits=[i for i,core,_ in tiles if core.contains(x,y)]
        return min(hits) if hits else None
    def load_report(self,tiles,objects):
        result=[]
        for index,core,expanded in tiles:
            core_objects=[obj for obj in objects if core.intersects(obj.bbox)]
            result.append({'index':index,'load':len(core_objects),'density':len(core_objects)/max(1,core.area),'core':core,'expanded':expanded})
        return result
    def coverage(self, bbox, tiles):
        uncovered=[]
        x0,y0,x1,y1=bbox
        for x in range(x0,x1):
            for y in range(y0,y1):
                if self.owner(x,y,tiles) is None: uncovered.append((x,y))
        return uncovered
    def balanced(self,tiles,objects):
        report=self.load_report(tiles,objects); loads=[x['load'] for x in report]
        return {'min':min(loads,default=0),'max':max(loads,default=0),'mean':sum(loads)/len(loads) if loads else 0,'spread':max(loads,default=0)-min(loads,default=0)}
    def area_report(self,tiles): return [{'index':i,'core_area':core.area,'expanded_area':expanded.area,'halo_overhead':expanded.area-core.area} for i,core,expanded in tiles]
    def deterministic(self,tiles): return tuple((i,core.x0,core.y0,core.x1,core.y1) for i,core,_ in tiles)==tuple(sorted((i,core.x0,core.y0,core.x1,core.y1) for i,core,_ in tiles))
    def edge_points(self,tiles): return sorted({point for _,core,_ in tiles for point in ((core.x0,core.y0),(core.x1,core.y1))})
    def partition_count(self,tiles): return len(tiles)
    def halo_fraction(self,tiles):
        if not tiles: return 0
        core=sum(core.area for _,core,_ in tiles); expanded=sum(expanded.area for _,_,expanded in tiles); return (expanded-core)/max(1,core)
    def non_overlapping_cores(self,tiles):
        for i,(_,left,_) in enumerate(tiles):
            for _,right,_ in tiles[i+1:]:
                if left.intersection(right): return False
        return True
    def core_bounds(self,tiles):
        if not tiles: return None
        return (min(c.x0 for _,c,_ in tiles),min(c.y0 for _,c,_ in tiles),max(c.x1 for _,c,_ in tiles),max(c.y1 for _,c,_ in tiles))
    def expanded_bounds(self,tiles):
        if not tiles: return None
        return (min(c.x0 for _,_,c in tiles),min(c.y0 for _,_,c in tiles),max(c.x1 for _,_,c in tiles),max(c.y1 for _,_,c in tiles))
    def query_tiles(self,tiles,area):
        target=area if isinstance(area,Rect) else Rect(*area); return [item for item in tiles if item[2].intersects(target)]
    def owners_for_objects(self,objects,tiles): return {obj.key:self.owner((obj.bbox.x0+obj.bbox.x1)//2,(obj.bbox.y0+obj.bbox.y1)//2,tiles) for obj in objects}
    def load_variance(self,tiles,objects):
        loads=[len([o for o in objects if core.intersects(o.bbox)]) for _,core,_ in tiles]; mean=sum(loads)/len(loads) if loads else 0; return sum((x-mean)**2 for x in loads)/len(loads) if loads else 0
    def dense_tiles(self,tiles,objects,limit): return [item for item in self.load_report(tiles,objects) if item['load']>=limit]
    def sparse_tiles(self,tiles,objects,limit): return [item for item in self.load_report(tiles,objects) if item['load']<limit]
    def report(self,tiles,objects): return {'count':len(tiles),'coverage':not self.coverage(self.core_bounds(tiles),tiles) if tiles else False,'balanced':self.balanced(tiles,objects),'halo_fraction':self.halo_fraction(tiles),'non_overlapping':self.non_overlapping_cores(tiles)}
    def valid(self): return self.target_load>0 and self.min_size>0 and self.max_depth>=0
    def limits(self): return {'target_load':self.target_load,'min_size':self.min_size,'max_depth':self.max_depth,'halo':self.halo}
