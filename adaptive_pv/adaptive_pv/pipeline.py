"""Production-oriented pipeline state, configuration, and execution reports."""
from dataclasses import dataclass, field, asdict
from enum import Enum
import json, time

class Mode(str,Enum): FULL='full'; PARTITIONED='partitioned'; INCREMENTAL='incremental'
class Stage(str,Enum): READ='read'; ANALYZE='analyze'; PARTITION='partition'; CACHE='cache'; SCHEDULE='schedule'; GEOMETRY='geometry'; MERGE='merge'; REPORT='report'

@dataclass
class ResourceLimits:
    workers: int=2; queue_limit: int=256; memory_limit_kb: int=2*1024*1024; task_budget: int=10**9
    def validate(self):
        if not 1<=self.workers<=64: raise ValueError('workers outside supported range')
        if self.queue_limit<1 or self.memory_limit_kb<1 or self.task_budget<1: raise ValueError('resource limits must be positive')

@dataclass
class PipelineConfig:
    mode: Mode=Mode.FULL; layer: int=0; halo: int=0; target_objects: int=500; max_tiles: int=64
    rules: dict=field(default_factory=dict); limits: ResourceLimits=field(default_factory=ResourceLimits)
    def validate(self):
        self.limits.validate()
        if self.layer<0 or self.halo<0 or self.target_objects<1 or self.max_tiles<1: raise ValueError('invalid pipeline configuration')
        return self
    @classmethod
    def from_dict(cls,data):
        limits=ResourceLimits(**data.get('limits',{})); mode=Mode(data.get('mode','full'))
        return cls(mode=mode,layer=data.get('layer',0),halo=data.get('halo',0),target_objects=data.get('target_objects',500),max_tiles=data.get('max_tiles',64),rules=data.get('rules',{}),limits=limits).validate()
    @classmethod
    def from_json(cls,path):
        with open(path) as stream: return cls.from_dict(json.load(stream))
    def to_dict(self):
        data=asdict(self); data['mode']=self.mode.value; return data
    def with_mode(self,mode): data=self.to_dict(); data['mode']=mode; return PipelineConfig.from_dict(data)
    def with_layer(self,layer): data=self.to_dict(); data['layer']=layer; return PipelineConfig.from_dict(data)
    def estimated_memory(self,objects): return objects*96+self.limits.workers*1024*1024
    def within_memory(self,objects): return self.estimated_memory(objects)<=self.limits.memory_limit_kb*1024
    def mode_is_local(self): return self.mode==Mode.INCREMENTAL
    def mode_is_partitioned(self): return self.mode==Mode.PARTITIONED

@dataclass
class StageRecord:
    stage: str; duration_s: float; objects: int=0; bytes_used: int=0; tasks: int=0; fallback: str=''

class ExecutionReport:
    def __init__(self,mode): self.mode=mode.value if isinstance(mode,Mode) else str(mode); self.records=[]; self.started=time.time(); self.correct=True; self.violations=0
    def record(self,stage,start,objects=0,bytes_used=0,tasks=0,fallback=''):
        self.records.append(StageRecord(str(stage),time.perf_counter()-start,objects,bytes_used,tasks,fallback)); self.correct=self.correct and not fallback; return self.records[-1]
    def add(self,record): self.records.append(record); self.correct=self.correct and not record.fallback
    def totals(self):
        return {'wall_s':sum(r.duration_s for r in self.records),'objects':sum(r.objects for r in self.records),'bytes_used':max((r.bytes_used for r in self.records),default=0),'tasks':sum(r.tasks for r in self.records),'fallbacks':[r.fallback for r in self.records if r.fallback]}
    def to_dict(self): return {'mode':self.mode,'started':self.started,'correct':self.correct,'violations':self.violations,'stages':[asdict(r) for r in self.records],'totals':self.totals()}
    def stage(self,name): return [record for record in self.records if record.stage==str(name)]
    def duration(self,name): return sum(record.duration_s for record in self.stage(name))
    def mark_incorrect(self,reason): self.correct=False; self.records.append(StageRecord('correctness',0,fallback=reason))
    def fallback_count(self): return len([record for record in self.records if record.fallback])
    def phase_names(self): return tuple(record.stage for record in self.records)
    def object_total(self): return sum(record.objects for record in self.records)
    def task_total(self): return sum(record.tasks for record in self.records)
    def memory_peak(self): return max((record.bytes_used for record in self.records),default=0)
    def has_stage(self,name): return bool(self.stage(name))
    def write(self,path):
        with open(path,'w') as stream: json.dump(self.to_dict(),stream,indent=2)

class PipelineState:
    def __init__(self,config): self.config=config.validate(); self.phase=Stage.READ; self.report=ExecutionReport(config.mode); self.errors=[]
    def transition(self,stage):
        self.phase=Stage(stage); return self.phase
    def fail(self,error): self.errors.append(str(error)); self.report.correct=False; return error
    def snapshot(self): return {'phase':self.phase.value,'errors':list(self.errors),'report':self.report.to_dict(),'config':self.config.to_dict()}
    def begin_stage(self,stage): self.transition(stage); return time.perf_counter()
    def end_stage(self,start,stage,objects=0,bytes_used=0,tasks=0,fallback=''): return self.report.record(stage,start,objects,bytes_used,tasks,fallback)
    def is_healthy(self): return not self.errors and self.report.correct
    def require_healthy(self):
        if not self.is_healthy(): raise RuntimeError('pipeline is unhealthy: '+repr(self.errors))
        return True
    def write(self,path):
        with open(path,'w') as stream: json.dump(self.snapshot(),stream,indent=2)
    def stages_completed(self): return tuple(record.stage for record in self.report.records)
    def fallback_reasons(self): return tuple(record.fallback for record in self.report.records if record.fallback)
    def elapsed(self): return self.report.totals()['wall_s']
    def violation_count(self): return self.report.violations
    def set_violation_count(self,count): self.report.violations=count
    def record_error(self,error): self.errors.append(str(error)); self.report.correct=False
    def clear_errors(self): self.errors.clear()
    def config_summary(self): return {'mode':self.config.mode.value,'layer':self.config.layer,'workers':self.config.limits.workers,'memory_limit_kb':self.config.limits.memory_limit_kb}
    def report_summary(self): return {'healthy':self.is_healthy(),'phase':self.phase.value,'elapsed_s':self.elapsed(),'fallbacks':len(self.fallback_reasons()),'violations':self.violation_count()}
    def reset(self): self.phase=Stage.READ; self.report=ExecutionReport(self.config.mode); self.errors.clear()
    def validate_transition(self,stage):
        allowed={Stage.READ:{Stage.ANALYZE},Stage.ANALYZE:{Stage.PARTITION,Stage.GEOMETRY},Stage.PARTITION:{Stage.CACHE,Stage.SCHEDULE},Stage.CACHE:{Stage.SCHEDULE,Stage.GEOMETRY},Stage.SCHEDULE:{Stage.GEOMETRY},Stage.GEOMETRY:{Stage.MERGE},Stage.MERGE:{Stage.REPORT},Stage.REPORT:set()}
        return Stage(stage) in allowed.get(self.phase,set())
    def safe_transition(self,stage):
        if not self.validate_transition(stage):
            self.record_error('invalid transition '+self.phase.value+' -> '+str(stage))
            return False
        self.transition(stage)
        return True
    def record_stage(self,stage,start,objects=0,bytes_used=0,tasks=0,fallback=''):
        self.transition(stage)
        return self.end_stage(start,stage,objects,bytes_used,tasks,fallback)
    def stage_report(self):
        return [asdict(record) for record in self.report.records]
    def resource_report(self):
        return {'objects':self.report.object_total(),'tasks':self.report.task_total(),'peak_bytes':self.report.memory_peak()}
