"""Configuration loading, schema validation, and deterministic overrides."""
import json,os
from dataclasses import dataclass,field,asdict

@dataclass
class CacheConfig:
    capacity: int=256; byte_budget: int=64*1024*1024; invalidate_on_edit: bool=True
@dataclass
class PartitionConfig:
    target_objects: int=500; max_tiles: int=64; min_size: int=16; max_depth: int=8; halo: int=0
@dataclass
class RuleConfig:
    spacing: int=0; width: int=0; area: int=0; overlap: bool=False
@dataclass
class FrameworkConfig:
    mode: str='full'; layer: int=0; cache: CacheConfig=field(default_factory=CacheConfig); partition: PartitionConfig=field(default_factory=PartitionConfig); rules: RuleConfig=field(default_factory=RuleConfig); workers: int=2
    def validate(self):
        if self.mode not in ('full','partitioned','incremental'): raise ValueError(self.mode)
        if self.layer<0 or self.workers<1: raise ValueError('invalid top-level configuration')
        if self.cache.capacity<1 or self.cache.byte_budget<1: raise ValueError('invalid cache configuration')
        if self.partition.target_objects<1 or self.partition.max_tiles<1 or self.partition.min_size<1 or self.partition.max_depth<0: raise ValueError('invalid partition configuration')
        if min(self.rules.spacing,self.rules.width,self.rules.area)<0: raise ValueError('invalid rule configuration')
        return self
    @classmethod
    def from_dict(cls,data):
        return cls(data.get('mode','full'),data.get('layer',0),CacheConfig(**data.get('cache',{})),PartitionConfig(**data.get('partition',{})),RuleConfig(**data.get('rules',{})),data.get('workers',2)).validate()
    @classmethod
    def from_json(cls,path):
        with open(path) as stream: return cls.from_dict(json.load(stream))
    def to_dict(self): return asdict(self)
    def merge(self,overrides):
        data=self.to_dict()
        for key,value in overrides.items():
            if isinstance(value,dict) and isinstance(data.get(key),dict): data[key].update(value)
            else: data[key]=value
        return FrameworkConfig.from_dict(data)
    def rule_halo(self): return max(self.rules.spacing,self.rules.width)
    def cache_budget(self): return self.cache.byte_budget
    def enabled_rules(self): return tuple(name for name,value in asdict(self.rules).items() if value)
    def environment(self): return {'ADAPTIVE_PV_MODE':self.mode,'ADAPTIVE_PV_LAYER':str(self.layer),'ADAPTIVE_PV_WORKERS':str(self.workers)}
    def partition_limits(self): return asdict(self.partition)
    def cache_limits(self): return asdict(self.cache)
    def rules_dict(self): return asdict(self.rules)
    def is_bounded(self): return self.limits.memory_limit_kb<2*1024*1024 and self.limits.queue_limit<100000
    def copy(self): return FrameworkConfig.from_dict(self.to_dict())
    def update_rule(self,name,value): data=self.to_dict(); data['rules'][name]=value; return FrameworkConfig.from_dict(data)
    def update_partition(self,**values): data=self.to_dict(); data['partition'].update(values); return FrameworkConfig.from_dict(data)

class ConfigResolver:
    def __init__(self,defaults=None): self.defaults=defaults or FrameworkConfig(); self.sources=[]
    def load(self,path=None,env=None,overrides=None):
        config=self.defaults
        if path: config=FrameworkConfig.from_json(path); self.sources.append(os.fspath(path))
        env=env or os.environ; values={}
        if 'ADAPTIVE_PV_MODE' in env: values['mode']=env['ADAPTIVE_PV_MODE']
        if 'ADAPTIVE_PV_LAYER' in env: values['layer']=int(env['ADAPTIVE_PV_LAYER'])
        if 'ADAPTIVE_PV_WORKERS' in env: values['workers']=int(env['ADAPTIVE_PV_WORKERS'])
        if values: config=config.merge(values); self.sources.append('environment')
        if overrides: config=config.merge(overrides); self.sources.append('overrides')
        return config.validate()
    def describe(self,config): return {'sources':list(self.sources),'config':config.to_dict()}
    def reset(self): self.sources.clear(); return self
    def has_source(self,name): return name in self.sources
    def source_count(self): return len(self.sources)
    def validate_file(self,path): return FrameworkConfig.from_json(path).validate()
    def default(self): return self.defaults.copy()
    def current_sources(self): return tuple(self.sources)
    def load_defaults(self): self.sources.append('defaults'); return self.defaults.copy()
    def resolve_mode(self,requested=None): return requested or self.defaults.mode
    def resolve_layer(self,requested=None): return self.defaults.layer if requested is None else requested
