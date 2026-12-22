"""Execution attribution, resource gates, and regression comparison."""
from dataclasses import dataclass, asdict
import csv,json,time,statistics,os
from typing import Optional

@dataclass
class Sample:
    mode: str; wall_s: float; rss_kb: Optional[int]; objects: int=0; checked_fraction: float=1.0; cache_hits: int=0; cache_misses: int=0; fallback: str=''

class Attribution:
    def __init__(self, memory_limit_kb=2*1024*1024): self.memory_limit_kb=memory_limit_kb; self.samples=[]; self.phases={}
    def phase(self,name):
        owner=self
        class Timer:
            def __enter__(self): self.start=time.perf_counter(); return self
            def __exit__(self,*args): owner.phases[name]=owner.phases.get(name,0)+time.perf_counter()-self.start
        return Timer()
    def record(self,sample): self.samples.append(sample); return sample
    def gate(self,rss_kb):
        return rss_kb is None or rss_kb<=self.memory_limit_kb
    def summary(self,mode=None):
        rows=[s for s in self.samples if mode is None or s.mode==mode]
        if not rows: return {}
        values=sorted(s.wall_s for s in rows); p95=statistics.quantiles(values,n=20,method='inclusive')[18] if len(values)>1 else values[0]
        rss=[s.rss_kb for s in rows if s.rss_kb is not None]
        return {'mode':mode,'count':len(rows),'p50_s':statistics.median(values),'p95_s':p95,'peak_rss_kb':max(rss) if rss else None,'cache_hits':sum(s.cache_hits for s in rows),'cache_misses':sum(s.cache_misses for s in rows),'correctness_gates':all(self.gate(x) for x in rss)}
    def report(self): return {'phases':dict(self.phases),'samples':[asdict(s) for s in self.samples],'summaries':{m:self.summary(m) for m in sorted({s.mode for s in self.samples})}}
    def write(self,path):
        if str(path).endswith('.csv'):
            with open(path,'w',newline='') as stream:
                fields=['mode','wall_s','rss_kb','objects','checked_fraction','cache_hits','cache_misses','fallback']; writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows(asdict(s) for s in self.samples)
        else:
            with open(path,'w') as stream: json.dump(self.report(),stream,indent=2)
    def sample_count(self): return len(self.samples)
    def modes(self): return tuple(sorted({sample.mode for sample in self.samples}))
    def peak_rss(self): return max((sample.rss_kb for sample in self.samples if sample.rss_kb is not None),default=None)
    def total_wall(self): return sum(sample.wall_s for sample in self.samples)
    def cache_totals(self): return {'hits':sum(sample.cache_hits for sample in self.samples),'misses':sum(sample.cache_misses for sample in self.samples)}

def compare(reference, candidate):
    key=lambda v:(v.rule,v.layer,v.x,v.y,v.geometry)
    a=sorted(key(v) for v in reference); b=sorted(key(v) for v in candidate)
    return {'equal':a==b,'missing':list(set(a)-set(b)),'extra':list(set(b)-set(a))}
