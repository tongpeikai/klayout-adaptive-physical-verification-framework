"""Unified execution path for full, partitioned, and incremental checks."""
from .analyzer import HierarchicalAnalyzer
from .cache import GeometryCache
from .dependency import HierarchyDependencies
from .incremental import IncrementalVerifier
from .partition import AdaptivePartitioner
from .spatial import DensityPartitioner, IndexedObject, Rect
from .scheduler import ResourceScheduler
from .metrics import Metrics
from .violations import deduplicate

class VerificationEngine:
    def __init__(self, verifier, layer, target_objects=500, max_tiles=64, cache_capacity=256, halo=0, workers=2):
        self.verifier=verifier; self.layer=layer; self.target_objects=target_objects; self.max_tiles=max_tiles; self.halo=halo; self.workers=workers
        # KLayout database objects are not assumed thread-safe; geometry tasks
        # therefore run serially while the scheduler still enforces queue and
        # budget bounds. Pure post-processing may use the caller's workers.
        self.cache=GeometryCache(cache_capacity); self.scheduler=ResourceScheduler(workers=1,max_queue=max_tiles,budget=10**9); self.dependencies=None; self.last_results=[]
        self.partition_fallbacks=0
        self.incremental_execution_s=0.0; self.correctness_check_s=0.0; self.fallback_s=0.0
        self.metrics=Metrics()
    def prepare(self, layout):
        self.dependencies=HierarchyDependencies.from_layout(layout)
        stats=HierarchicalAnalyzer().analyze(layout); top=layout.top_cell(); b=top.bbox()
        count=sum(s['shapes']+s['instances'] for s in stats.values())
        # Build the production partition plan from real recursive KLayout shape
        # bboxes.  The legacy grid partitioner remains available for compatibility.
        objects=[]
        iterator=layout.top_cell().begin_shapes_rec(self.layer); index=0
        while not iterator.at_end():
            sb=iterator.shape().bbox(); objects.append(IndexedObject(str(index),Rect(sb.left,sb.bottom,sb.right,sb.top),self.layer)); index+=1; iterator.next()
        density=DensityPartitioner(target_load=max(1,self.target_objects),min_size=1,max_depth=8,halo=self.halo)
        planned=density.partition(Rect(b.left,b.bottom,b.right,b.top),objects)
        self.tiles=[type('TilePlan',(),{'index':i,'x0':core.x0,'y0':core.y0,'x1':core.x1,'y1':core.y1,'halo':self.halo,'expanded':(expanded.x0,expanded.y0,expanded.x1,expanded.y1)})() for i,core,expanded in planned]
        if not self.tiles: self.tiles=AdaptivePartitioner(self.max_tiles,self.target_objects,self.halo).partition((b.left,b.bottom,b.right,b.top),count)
        return stats
    def full(self, layout):
        with self.metrics.time('geometry_check_full'): self.last_results=self.verifier.verify(layout,self.layer)
        return list(self.last_results)
    def partitioned(self, layout):
        key=('partitioned',layout.top_cell().name,self.layer,self.halo,self.cache.generation)
        cached=self.cache.get(key)
        if cached is not None: return list(cached)
        for tile in self.tiles:
            geometry_key=('geometry',layout.top_cell().name,self.layer,tile.expanded,self.cache.generation)
            geometry=self.cache.get(geometry_key)
            if geometry is None:
                geometry=self.verifier.geometry_region(layout,self.layer,tile.expanded); self.cache.put(geometry_key,geometry)
            if not self.scheduler.submit(max(1,(tile.x1-tile.x0)*(tile.y1-tile.y0)), self.verifier.verify_region_object, geometry, self.layer):
                return self.verifier.verify(layout,self.layer)
        with self.metrics.time('geometry_check_partitioned'): raw=[v for result in self.scheduler.run() for v in result]
        result=deduplicate(raw, quantum=max(1,self.halo))
        reference=self.verifier.verify(layout,self.layer)
        signature=lambda xs: sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in xs)
        if signature(result) != signature(reference):
            self.partition_fallbacks += 1
            result=list(reference)
        self.cache.put(key,result); return list(result)
    def incremental(self, layout, changes):
        import time
        self.incremental_fallbacks=0; self.incremental_execution_s=0.0; self.correctness_check_s=0.0; self.fallback_s=0.0
        started=time.perf_counter()
        if self.dependencies is None: self.prepare(layout)
        iv=IncrementalVerifier(self.halo); previous=self.last_results or self.full(layout)
        regions=[]
        for change in changes:
            region=self.dependencies.affected_bbox(change.cell or layout.top_cell().name,change.bbox,self.halo)
            if region is None: return self.full(layout)
            regions.append(region)
        if not regions: return list(previous)
        x0=min(r[0] for r in regions); y0=min(r[1] for r in regions); x1=max(r[2] for r in regions); y1=max(r[3] for r in regions)
        current=self.verifier.verify_region(layout,self.layer,(x0,y0,x1,y1))
        kept=[v for v in previous if not (x0<=v.x<=x1 and y0<=v.y<=y1)]
        candidate=deduplicate(kept+current); check_started=time.perf_counter(); reference=self.verifier.verify(layout,self.layer); self.correctness_check_s=time.perf_counter()-check_started
        if sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in candidate) != sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in reference):
            fallback_started=time.perf_counter(); self.last_results=list(reference); self.fallback_s=time.perf_counter()-fallback_started; self.incremental_fallbacks=getattr(self,'incremental_fallbacks',0)+1
        else: self.last_results=candidate
        self.cache.invalidate(('partitioned',))
        self.incremental_execution_s=time.perf_counter()-started
        return list(self.last_results)
    def report(self):
        self.metrics.data['cache']={'hits':self.cache.hits,'misses':self.cache.misses,'hit_rate':self.cache.hit_rate,'bytes_used':self.cache.bytes_used}
        self.metrics.data['scheduler']={'queued_budget':self.scheduler.budget,'used_budget':self.scheduler.used,'workers':self.scheduler.workers}
        return self.metrics.finish()
    def run(self,layout,mode='full',changes=()):
        if not self.dependencies: self.prepare(layout)
        if mode=='full': return self.full(layout)
        if mode=='partitioned': return self.partitioned(layout)
        if mode=='incremental': return self.incremental(layout,changes)
        raise ValueError('unknown verification mode: '+str(mode))
    def correctness(self,reference,candidate):
        return sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in reference)==sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in candidate)
    def invalidate_cells(self,cells):
        if self.dependencies is None: return 0
        return self.cache.invalidate_dependency(cells,self.dependencies)
    def tile_report(self):
        return [{'index':i,'core':(c.x0,c.y0,c.x1,c.y1),'expanded':(e.x0,e.y0,e.x1,e.y1)} for i,c,e in getattr(self,'tiles',[])]
    def state(self):
        return {'layer':self.layer,'tiles':len(getattr(self,'tiles',())),'cache':self.cache.snapshot(),'scheduler':self.scheduler.snapshot(),'partition_fallbacks':self.partition_fallbacks,'incremental_fallbacks':getattr(self,'incremental_fallbacks',0)}
    def plan(self,layout,mode):
        if self.dependencies is None: self.prepare(layout)
        if mode not in ('full','partitioned','incremental'): raise ValueError(mode)
        return {'mode':mode,'tiles':len(self.tiles),'dependencies':len(self.dependencies.dependencies),'halo':self.halo,'layer':self.layer}
    def verify_with_reference(self,layout,mode,changes=()):
        reference=self.full(layout); candidate=self.run(layout,mode,changes); return candidate,self.correctness(reference,candidate)
    def cache_report(self): return self.cache.snapshot()
    def scheduling_report(self): return self.scheduler.snapshot()
    def geometry_versions(self): return self.cache.generation
    def fallback_report(self): return {'partitioned':self.partition_fallbacks,'incremental':getattr(self,'incremental_fallbacks',0)}
    def clear(self): self.cache.clear(); self.dependencies=None; self.last_results=[]; self.partition_fallbacks=0; self.incremental_fallbacks=0
    def mode_supported(self,mode): return mode in ('full','partitioned','incremental')
    def last_result_count(self): return len(self.last_results)
    def layer_index(self): return self.layer
    def halo_size(self): return self.halo
    def tile_count(self): return len(getattr(self,'tiles',()))
    def dependency_count(self): return len(self.dependencies.dependencies) if self.dependencies else 0
    def has_fallback(self): return bool(self.partition_fallbacks or getattr(self,'incremental_fallbacks',0))
    def healthy(self): return not self.has_fallback()
    def result_signature(self): return tuple(sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in self.last_results))
    def cache_entries(self): return len(self.cache)
    def resource_bounded(self): return self.scheduler.used<=self.scheduler.budget
    def ready(self): return self.dependencies is not None and hasattr(self,'tiles')
    def valid(self): return self.layer>=0 and self.halo>=0 and self.scheduler.valid()
    def version(self): return '1.1.0'
    def name(self): return 'VerificationEngine'
