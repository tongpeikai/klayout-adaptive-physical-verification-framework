"""Resource and correctness diagnostics for regression gates."""
from dataclasses import dataclass,asdict
import time,statistics,collections

@dataclass
class TaskTrace:
    task_id: str; state: str='queued'; cost: int=0; wall_s: float=0.0; error: str=''
    def start(self): self.state='running'; self._start=time.perf_counter()
    def finish(self): self.wall_s=time.perf_counter()-getattr(self,'_start',time.perf_counter()); self.state='done'
    def fail(self,error): self.wall_s=time.perf_counter()-getattr(self,'_start',time.perf_counter()); self.state='failed'; self.error=str(error)

class ResourceLedger:
    def __init__(self,limit_kb=2*1024*1024,budget=10**9): self.limit_kb=limit_kb; self.budget=budget; self.peak_kb=0; self.spent=0; self.released=0; self.events=[]
    def reserve(self,cost,task):
        if cost<0 or self.spent+cost>self.budget: return False
        self.spent+=cost; self.events.append(('reserve',task,cost)); return True
    def release(self,cost,task): self.spent=max(0,self.spent-cost); self.released+=cost; self.events.append(('release',task,cost))
    def sample(self,rss_kb):
        if rss_kb is not None: self.peak_kb=max(self.peak_kb,rss_kb)
        return self.peak_kb<=self.limit_kb if rss_kb is not None else True
    def gate(self): return self.spent<=self.budget and self.peak_kb<=self.limit_kb
    def report(self): return {'budget':self.budget,'spent':self.spent,'released':self.released,'peak_rss_kb':self.peak_kb,'within_limits':self.gate(),'events':len(self.events)}

class RegressionMonitor:
    def __init__(self): self.baselines={}; self.observations=collections.defaultdict(list)
    def set_baseline(self,name,value): self.baselines[name]=value
    def observe(self,name,value): self.observations[name].append(value)
    def summary(self,name):
        values=self.observations.get(name,[]); baseline=self.baselines.get(name)
        if not values: return {'name':name,'count':0,'baseline':baseline}
        return {'name':name,'count':len(values),'p50':statistics.median(values),'p95':statistics.quantiles(values,n=20,method='inclusive')[18] if len(values)>1 else values[0],'baseline':baseline,'regressed':baseline is not None and statistics.median(values)>baseline*1.2}
    def all(self): return {name:self.summary(name) for name in sorted(set(self.baselines)|set(self.observations))}
    def has_regression(self): return any(item['regressed'] for item in self.all().values())
    def names(self): return tuple(sorted(set(self.baselines)|set(self.observations)))
    def clear(self): self.baselines.clear(); self.observations.clear()
    def values(self,name): return tuple(self.observations.get(name,()))
    def baseline(self,name): return self.baselines.get(name)

class CorrectnessGate:
    def __init__(self): self.checks=[]
    def check(self,name,expected,actual):
        equal=expected==actual; self.checks.append({'name':name,'equal':equal}); return equal
    def require(self):
        failures=[x for x in self.checks if not x['equal']]
        if failures: raise AssertionError('correctness gate failed: '+repr(failures))
        return True
    def report(self): return {'checks':list(self.checks),'passed':all(x['equal'] for x in self.checks)}
    def count(self): return len(self.checks)
    def failures(self): return tuple(x['name'] for x in self.checks if not x['equal'])
    def reset(self): self.checks.clear()
    def check_set(self,name,expected,actual,key=lambda x:x): return self.check(name,sorted(map(key,expected)),sorted(map(key,actual)))
    def passed_count(self): return sum(1 for item in self.checks if item['equal'])
