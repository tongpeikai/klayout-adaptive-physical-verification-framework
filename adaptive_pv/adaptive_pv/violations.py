from dataclasses import dataclass
@dataclass(frozen=True)
class Violation:
    rule: str; layer: int; x: int; y: int; detail: str=''
    geometry: tuple = ()
def deduplicate(items, quantum=1):
    seen=set(); out=[]
    for v in items:
        gkey=tuple(round(z/quantum) for z in v.geometry) if v.geometry else ()
        k=(v.rule,v.layer,round(v.x/quantum),round(v.y/quantum),gkey)
        if k not in seen: seen.add(k); out.append(v)
    return out
