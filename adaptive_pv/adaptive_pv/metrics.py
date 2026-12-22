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
    def write(self,path):
        with open(path,'w',newline='') as f:
            if str(path).endswith('.csv'):
                w=csv.writer(f); w.writerow(['metric','value']); [w.writerow([k,v]) for k,v in self.data.items()]
            else: json.dump(self.finish(),f,indent=2)
