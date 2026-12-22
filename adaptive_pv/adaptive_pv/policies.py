"""Correctness and resource policies shared by execution modes."""
from dataclasses import dataclass
from enum import Enum

class FallbackReason(str,Enum): NO_DEPENDENCY='no_dependency'; CACHE_MISS='cache_miss'; DIFFERENTIAL_MISMATCH='differential_mismatch'; BUDGET='budget'; EXCEPTION='exception'
@dataclass
class PolicyDecision:
    allowed: bool; mode: str; reason: str=''; cost: int=0

class VerificationPolicy:
    def __init__(self,memory_limit_kb=2*1024*1024,budget=10**9,allow_fallback=True): self.memory_limit_kb=memory_limit_kb; self.budget=budget; self.allow_fallback=allow_fallback
    def choose(self,requested,has_dependency,estimated_cost,rss_kb=None):
        if requested=='incremental' and not has_dependency: return self.fallback(FallbackReason.NO_DEPENDENCY,estimated_cost)
        if estimated_cost>self.budget: return self.fallback(FallbackReason.BUDGET,estimated_cost)
        if rss_kb is not None and rss_kb>self.memory_limit_kb: return self.fallback(FallbackReason.BUDGET,estimated_cost)
        return PolicyDecision(True,requested,cost=estimated_cost)
    def fallback(self,reason,cost=0):
        if not self.allow_fallback: return PolicyDecision(False,'none',reason.value,cost)
        return PolicyDecision(True,'full',reason.value,cost)
    def differential(self, equal, cost=0): return PolicyDecision(equal,'candidate' if equal else 'full','' if equal else FallbackReason.DIFFERENTIAL_MISMATCH.value,cost)
    def resource_gate(self,rss_kb): return rss_kb is None or rss_kb<=self.memory_limit_kb
    def valid(self): return self.memory_limit_kb>0 and self.budget>0
    def describe(self): return {'memory_limit_kb':self.memory_limit_kb,'budget':self.budget,'allow_fallback':self.allow_fallback}
