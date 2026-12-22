"""Rule configuration and native KLayout Region rule execution."""
from dataclasses import dataclass, asdict
import json

@dataclass(frozen=True)
class Rule:
    name: str; kind: str; layer: int; value: int = 0; other_layer: int = -1; enabled: bool = True
    def validate(self):
        if self.kind not in {'spacing','width','overlap','area','enclosing'}: raise ValueError('unknown rule kind: '+self.kind)
        if self.layer<0 or self.value<0: raise ValueError('invalid rule')

class RuleSet:
    def __init__(self,rules=()): self.rules=tuple(rules); self._validate_unique()
    def _validate_unique(self):
        keys=set()
        for rule in self.rules:
            rule.validate(); key=(rule.name,rule.layer)
            if key in keys: raise ValueError('duplicate rule: '+rule.name)
            keys.add(key)
    @classmethod
    def from_dict(cls,data):
        return cls(Rule(**item) for item in data.get('rules',[]))
    @classmethod
    def from_json(cls,path):
        with open(path) as stream: return cls.from_dict(json.load(stream))
    def enabled(self): return tuple(rule for rule in self.rules if rule.enabled)
    def halo(self): return max((r.value for r in self.enabled()),default=0)
    def layers(self): return sorted({r.layer for r in self.enabled()} | {r.other_layer for r in self.enabled() if r.other_layer>=0})
    def to_dict(self): return {'rules':[asdict(r) for r in self.rules]}
    def by_layer(self,layer): return tuple(r for r in self.enabled() if r.layer==layer or r.other_layer==layer)
    def by_kind(self,kind): return tuple(r for r in self.enabled() if r.kind==kind)
    def names(self): return tuple(r.name for r in self.enabled())
    def describe(self): return [{'name':r.name,'kind':r.kind,'layer':r.layer,'value':r.value,'other_layer':r.other_layer} for r in self.enabled()]

class NativeRuleEngine:
    def __init__(self,ruleset): self.ruleset=ruleset
    def _region(self,layout,layer,bbox=None):
        import klayout.db as db
        top=layout.top_cell(); region=db.Region(top.begin_shapes_rec(layer))
        return region if bbox is None else region & db.Region(db.Box(*bbox))
    def run(self,layout,bbox=None):
        import klayout.db as db
        from .violations import Violation
        output=[]
        for rule in self.ruleset.enabled():
            region=self._region(layout,rule.layer,bbox); raw=region
            if rule.kind=='spacing': pairs=region.space_check(rule.value); output.extend(self._pairs(pairs,rule))
            elif rule.kind=='width': pairs=region.width_check(rule.value); output.extend(self._pairs(pairs,rule))
            elif rule.kind=='overlap':
                shapes=list(raw.each())
                for index,left in enumerate(shapes):
                    for right in shapes[index+1:]: output.extend(self._pairs(db.Region(left).overlapping(db.Region(right)),rule))
            elif rule.kind=='area':
                for polygon in region.each():
                    if polygon.area()<rule.value:
                        b=polygon.bbox(); output.append(Violation(rule.name,rule.layer,b.center().x,b.center().y,geometry=(b.left,b.bottom,b.right,b.top)))
            elif rule.kind=='enclosing' and rule.other_layer>=0:
                other=self._region(layout,rule.other_layer,bbox)
                for polygon in region.not_inside(other):
                    b=polygon.bbox(); output.append(Violation(rule.name,rule.layer,b.center().x,b.center().y,geometry=(b.left,b.bottom,b.right,b.top)))
        return output
    def _pairs(self,pairs,rule):
        from .violations import Violation
        out=[]
        for pair in pairs.each():
            b=pair.bbox(); out.append(Violation(rule.name,rule.layer,b.center().x,b.center().y,geometry=(b.left,b.bottom,b.right,b.top)))
        return out
    def run_layer(self,layout,layer):
        selected=RuleSet([rule for rule in self.ruleset.rules if layer is None or rule.layer==layer])
        return NativeRuleEngine(selected).run(layout)
    def check_rule(self,layout,rule,bbox=None):
        if rule not in self.ruleset.rules: raise KeyError(rule.name)
        return NativeRuleEngine(RuleSet([rule])).run(layout,bbox)
    def result_signature(self,violations): return tuple(sorted((v.rule,v.layer,v.x,v.y,v.geometry) for v in violations))
    def compare(self,left,right): return self.result_signature(left)==self.result_signature(right)
    def run_layers(self,layout,layers=None,bbox=None):
        selected=set(layers) if layers is not None else None; output=[]
        for rule in self.ruleset.enabled():
            if selected is None or rule.layer in selected: output.extend(NativeRuleEngine(RuleSet([rule])).run(layout,bbox))
        return output
    def violation_counts(self,violations):
        counts={}
        for item in violations: counts[item.rule]=counts.get(item.rule,0)+1
        return counts
    def rule_halo(self): return self.ruleset.halo()
    def enabled_layers(self): return self.ruleset.layers()
    def validate_layout(self,layout):
        available=set(layout.layer_indices()); return [r.name for r in self.ruleset.enabled() if r.layer not in available]
    def rule_names(self): return self.ruleset.names()
    def describe(self): return self.ruleset.describe()
    def run_bbox(self,layout,bbox): return self.run(layout,bbox)
    def run_full(self,layout): return self.run(layout)
    def has_rule(self,name): return any(rule.name==name for rule in self.ruleset.rules)
    def disabled_rules(self): return tuple(rule.name for rule in self.ruleset.rules if not rule.enabled)
    def severity(self,violation): return next((rule.value for rule in self.ruleset.rules if rule.name==violation.rule),0)
    def rule_enabled(self,name): return self.has_rule(name) and name not in self.disabled_rules()
    def total_rules(self): return len(self.ruleset.rules)
    def active_rule_count(self): return len(self.ruleset.enabled())
    def rule_layers(self): return {rule.name:rule.layer for rule in self.ruleset.enabled()}
    def rule_values(self): return {rule.name:rule.value for rule in self.ruleset.enabled()}
    def empty_result(self): return []
    def rule_by_name(self,name):
        for rule in self.ruleset.rules:
            if rule.name==name: return rule
        return None
    def rule_summary(self): return {'total':self.total_rules(),'active':self.active_rule_count(),'layers':self.enabled_layers(),'halo':self.rule_halo()}
    def check_available(self,layout): return not self.validate_layout(layout)
    def normalized(self,layout): return [rule for rule in self.ruleset.enabled() if rule.layer in layout.layer_indices()]
    def layer_rule_map(self):
        result={}
        for rule in self.ruleset.enabled(): result.setdefault(rule.layer,[]).append(rule.name)
        return {layer:tuple(names) for layer,names in result.items()}
