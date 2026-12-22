"""Local acceptance audit for all production invariants."""
from dataclasses import dataclass,asdict
import os,subprocess,sys,time

@dataclass
class AuditItem:
    name: str; passed: bool; detail: str=''; duration_s: float=0.0

class LocalAudit:
    def __init__(self,root): self.root=os.fspath(root); self.items=[]
    def check(self,name,fn):
        start=time.perf_counter()
        try: value=fn(); self.items.append(AuditItem(name,bool(value),str(value),time.perf_counter()-start)); return bool(value)
        except Exception as error: self.items.append(AuditItem(name,False,str(error),time.perf_counter()-start)); return False
    def check_package_imports(self):
        modules=['analyzer','analysis','cache','config','dependency','diagnostics','engine','geometry','graph','incremental','operations','partition','pipeline','policies','recovery','reporting','results','rules','runner','scheduler','spatial','transactions','verification','violations']
        return all(self.check('import:'+name,lambda name=name: __import__('adaptive_pv.'+name)) for name in modules)
    def run_tests(self,tests='adaptive_pv/tests'):
        process=subprocess.run([sys.executable,'-m','pytest','-q',tests],cwd=self.root,capture_output=True,text=True)
        self.items.append(AuditItem('pytest',process.returncode==0,process.stdout[-500:],0)); return process.returncode==0
    def check_resource(self,rss_kb,limit=2*1024*1024): return self.check('memory_limit',lambda:rss_kb is None or rss_kb<limit)
    def passed(self): return bool(self.items) and all(item.passed for item in self.items)
    def failures(self): return tuple(item for item in self.items if not item.passed)
    def report(self): return {'passed':self.passed(),'items':[asdict(item) for item in self.items],'failures':[asdict(item) for item in self.failures()]}
    def write(self,path):
        import json
        with open(path,'w') as stream: json.dump(self.report(),stream,indent=2)
    def names(self): return tuple(item.name for item in self.items)
    def durations(self): return {item.name:item.duration_s for item in self.items}
    def count(self): return len(self.items)
    def require(self):
        if not self.passed(): raise AssertionError(self.failures())
        return True
    def reset(self): self.items.clear()
