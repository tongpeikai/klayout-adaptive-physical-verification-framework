"""High-level runner used by CLI and experiments."""
from dataclasses import dataclass
import time,os
from .attribution import Attribution,Sample
from .pipeline import PipelineConfig,PipelineState,Mode
from .engine import VerificationEngine
from .verify import Verifier
from .incremental import Change

@dataclass
class RunOptions:
    mode: str='full'; layer: int=0; spacing: int=None; width: int=None; overlap: bool=False; area: int=None; repeats: int=1
    def validate(self):
        if self.mode not in ('full','partitioned','incremental'): raise ValueError(self.mode)
        if self.repeats<1: raise ValueError('repeats must be positive')
        return self

class VerificationRunner:
    def __init__(self,options=None,config=None):
        self.options=(options or RunOptions()).validate(); self.config=(config or PipelineConfig(layer=self.options.layer,mode=Mode(self.options.mode))).validate(); self.attribution=Attribution(self.config.limits.memory_limit_kb); self.history=[]
    def build_engine(self):
        verifier=Verifier(self.options.spacing,self.options.width,self.options.overlap,self.options.area)
        return VerificationEngine(verifier,self.options.layer,target_objects=self.config.target_objects,max_tiles=self.config.max_tiles,halo=self.config.halo or max(self.options.spacing or 0,self.options.width or 0),workers=self.config.limits.workers)
    def read(self,path):
        import klayout.db as db
        layout=db.Layout(); start=time.perf_counter(); layout.read(path); self.attribution.phases['read']=time.perf_counter()-start; return layout
    def run_once(self,layout,changes=()):
        engine=self.build_engine(); engine.prepare(layout); start=time.perf_counter()
        if self.options.mode=='full': result=engine.full(layout)
        elif self.options.mode=='partitioned': result=engine.partitioned(layout)
        else: result=engine.incremental(layout,changes)
        wall=time.perf_counter()-start; metrics=engine.report(); metrics['engine']=engine.state(); self.history.append(metrics); self.attribution.record(Sample(self.options.mode,wall,metrics.get('rss_kb'),0,1.0,engine.cache.hits,engine.cache.misses))
        return result,engine,metrics
    def warm_and_measure(self,path,changes=()):
        layout=self.read(path); self.run_once(layout,changes); samples=[]
        for _ in range(self.options.repeats):
            result,engine,metrics=self.run_once(layout,changes); samples.append((result,metrics))
        return samples
    def compare_modes(self,layout,changes=()):
        full_engine=self.build_engine(); full_engine.prepare(layout); reference=full_engine.full(layout)
        results={"full":reference}
        partition_engine=self.build_engine(); partition_engine.prepare(layout); results['partitioned']=partition_engine.partitioned(layout)
        incremental_engine=self.build_engine(); incremental_engine.prepare(layout); incremental_engine.full(layout); results['incremental']=incremental_engine.incremental(layout,changes)
        signature=lambda xs: sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in xs)
        return results,{mode:signature(result)==signature(reference) for mode,result in results.items()}
    def report(self): return {'attribution':self.attribution.report(),'history':self.history,'options':self.options.__dict__,'config':self.config.to_dict()}
    def write_report(self,path):
        import json
        with open(path,'w') as stream: json.dump(self.report(),stream,indent=2)
    def mode_results(self,layout,changes=()):
        engine=self.build_engine(); engine.prepare(layout); full=engine.full(layout); partitioned=engine.partitioned(layout); engine.full(layout); incremental=engine.incremental(layout,changes)
        return {'full':full,'partitioned':partitioned,'incremental':incremental}
    def result_equal(self,results):
        signature=lambda values: sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in values)
        reference=signature(results['full']); return {mode:signature(value)==reference for mode,value in results.items()}
    def resource_ok(self,rss_kb): return rss_kb is None or rss_kb<=self.config.limits.memory_limit_kb
    def clear_history(self): self.history.clear(); self.attribution.samples.clear(); self.attribution.phases.clear()
    def sample_count(self): return len(self.attribution.samples)
    def phase_totals(self): return dict(self.attribution.phases)
    def errors(self): return [item for item in self.history if item.get('fallback')]
    def last_metrics(self): return self.history[-1] if self.history else {}
    def correctness_report(self,results): return self.result_equal(results)
    def mode_names(self): return ('full','partitioned','incremental')
    def has_samples(self): return bool(self.attribution.samples)
    def valid(self): return self.options.validate() is not None and self.config.validate() is not None
    def sample_modes(self): return self.attribution.modes()
