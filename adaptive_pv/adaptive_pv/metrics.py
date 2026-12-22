import csv,json,time,os
try: import resource
except ImportError: resource=None
class Metrics:
    def __init__(self): self.data={"timings":{},"cache":{},"scheduler":{}}
    def time(self,name):
        class C:
            def __enter__(s): s.t=time.perf_counter(); return s
            def __exit__(s,*a): self.data["timings"][name]=time.perf_counter()-s.t
        return C()
    def finish(self):
        if resource: rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        else:
            try:
                import psutil; rss=psutil.Process(os.getpid()).memory_info().rss//1024
            except ImportError: rss=None
        self.data["rss_kb"]=rss; return self.data
    def add(self,name,value): self.data.setdefault('counters',{})[name]=self.data.setdefault('counters',{}).get(name,0)+value
    def set(self,name,value): self.data.setdefault('counters',{})[name]=value
    def phase_snapshot(self): return dict(self.data.get('timings',{}))
    def merge(self,other):
        for key,value in other.data.get('timings',{}).items(): self.data['timings'][key]=self.data['timings'].get(key,0)+value
        for key,value in other.data.get('counters',{}).items(): self.add(key,value)
        return self
    def regression(self,baseline,limit=1.20):
        current=self.data.get('timings',{}); return {name:{'current':current.get(name),'baseline':value,'regressed':current.get(name,0)>value*limit} for name,value in baseline.items()}
    def valid(self):
        return all(value>=0 for value in self.data.get('timings',{}).values())
    def timing_names(self):
        return tuple(sorted(self.data.get('timings',{})))
    def write(self,path):
        with open(path,'w',newline='') as f:
            if str(path).endswith('.csv'):
                w=csv.writer(f); w.writerow(['metric','value']); [w.writerow([k,v]) for k,v in self.data.items()]
            else: json.dump(self.finish(),f,indent=2)
