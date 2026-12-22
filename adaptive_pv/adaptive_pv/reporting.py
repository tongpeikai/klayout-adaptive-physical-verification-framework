"""Portable reports for experiments and correctness diagnostics."""
import csv,json,datetime,platform,sys
from dataclasses import asdict

class ReportBuilder:
    def __init__(self,project='KLayout Adaptive Physical Verification Framework',version='1.1.0'):
        self.data={'project':project,'version':version,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.version.split()[0],'platform':platform.platform(),'runs':[]}
    def add_run(self,mode,metrics,result,config=None):
        self.data['runs'].append({'mode':mode,'metrics':metrics,'result':result.as_dict() if hasattr(result,'as_dict') else result,'config':config or {}}); return self
    def add_experiment(self,record): self.data['experiments']=self.data.get('experiments',[])+[record]; return self
    def summary(self):
        return {'project':self.data['project'],'version':self.data['version'],'runs':len(self.data['runs']),'experiments':len(self.data.get('experiments',[]))}
    def write_json(self,path):
        with open(path,'w') as stream: json.dump(self.data,stream,indent=2)
    def write_csv(self,path):
        rows=[]
        for run in self.data['runs']:
            row={'mode':run['mode']}; row.update(run.get('metrics',{})); row['violation_count']=run.get('result',{}).get('count'); rows.append(row)
        fields=sorted({key for row in rows for key in row})
        with open(path,'w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    def load_json(self,path):
        with open(path) as stream: self.data=json.load(stream)
        return self
    def run_count(self): return len(self.data['runs'])
    def experiment_count(self): return len(self.data.get('experiments',[]))
    def modes(self): return tuple(run['mode'] for run in self.data['runs'])
    def add_note(self,note): self.data.setdefault('notes',[]).append(str(note)); return self

class ReleaseAudit:
    def __init__(self): self.checks=[]
    def check(self,name,condition,detail=''): self.checks.append({'name':name,'passed':bool(condition),'detail':detail}); return bool(condition)
    def passed(self): return all(item['passed'] for item in self.checks)
    def failures(self): return tuple(item for item in self.checks if not item['passed'])
    def report(self): return {'passed':self.passed(),'checks':self.checks,'failures':self.failures()}
    def add_many(self,checks):
        for name,condition,detail in checks:
            self.check(name,condition,detail)
        return self
    def passed_count(self): return sum(1 for item in self.checks if item['passed'])
    def failure_count(self): return len(self.failures())
    def names(self): return tuple(item['name'] for item in self.checks)
