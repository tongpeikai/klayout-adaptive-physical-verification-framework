"""Multi-layer verification orchestration and rule result normalization."""
from dataclasses import dataclass,field,asdict
from .results import ViolationSet,DifferentialReport
from .rules import NativeRuleEngine,RuleSet
from .violations import deduplicate

@dataclass
class VerificationOptions:
    layers: tuple=(); mode: str='full'; halo: int=0; dedup_quantum: int=1; collect_geometry: bool=True
    def normalized(self,layout): return tuple(self.layers) if self.layers else tuple(layout.layer_indices())

@dataclass
class VerificationResult:
    violations: ViolationSet; mode: str; checked_layers: tuple; checked_regions: tuple=(); fallback: str=''; metadata: dict=field(default_factory=dict)
    def count(self): return len(self.violations)
    def signature(self): return self.violations.sorted()
    def as_dict(self): return {'mode':self.mode,'checked_layers':self.checked_layers,'checked_regions':self.checked_regions,'fallback':self.fallback,'count':self.count(),'metadata':self.metadata,'violations':[asdict(v) for v in self.violations]}
    def rules(self): return self.violations.rules()
    def layers(self): return self.violations.layers()
    def empty(self): return self.violations.empty()
    def bounds(self): return self.violations.bounds()

class MultiLayerVerifier:
    def __init__(self,ruleset=None,options=None): self.ruleset=ruleset or RuleSet(); self.options=options or VerificationOptions()
    def verify(self,layout,bbox=None,mode=None):
        selected=self.options.normalized(layout); engine=NativeRuleEngine(self.ruleset)
        result=[]
        for layer in selected:
            result.extend([v for v in engine.run(layout,bbox) if v.layer==layer])
        result=ViolationSet(deduplicate(result,self.options.dedup_quantum))
        return VerificationResult(result,mode or self.options.mode,selected,() if bbox is None else (bbox,),metadata={'rules':self.ruleset.names()})
    def verify_region(self,layout,bbox): return self.verify(layout,bbox,'region')
    def verify_full(self,layout): return self.verify(layout,None,'full')
    def compare(self,reference,candidate): return DifferentialReport(reference.violations,candidate.violations)
    def rule_counts(self,result): return result.violations.count_by_rule()
    def layer_counts(self,result): return result.violations.count_by_layer()
    def with_options(self,**changes):
        values=self.options.__dict__.copy(); values.update(changes); return MultiLayerVerifier(self.ruleset,VerificationOptions(**values))
    def validate(self,layout): return NativeRuleEngine(self.ruleset).validate_layout(layout)

class ResultAccumulator:
    def __init__(self): self.results=[]
    def add(self,result): self.results.append(result); return result
    def merged(self):
        if not self.results: return ViolationSet()
        values=[]
        for result in self.results: values.extend(result.violations)
        return ViolationSet(values).deduplicate()
    def regions(self): return tuple(region for result in self.results for region in result.checked_regions)
    def modes(self): return tuple(result.mode for result in self.results)
    def fallback_reasons(self): return tuple(result.fallback for result in self.results if result.fallback)
    def summary(self):
        merged=self.merged(); return {'runs':len(self.results),'modes':self.modes(),'violations':len(merged),'regions':len(self.regions()),'fallbacks':len(self.fallback_reasons())}
    def clear(self): self.results.clear()
    def count(self): return len(self.results)
    def latest(self): return self.results[-1] if self.results else None
    def violation_count(self): return len(self.merged())
    def has_mode(self,mode): return mode in self.modes()
    def all_equal(self,reference): return all(DifferentialReport(reference.violations,result.violations).equal for result in self.results)
