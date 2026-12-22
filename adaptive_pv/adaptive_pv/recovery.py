"""Failure handling and safe fallback policies."""
from dataclasses import dataclass
from enum import Enum
import traceback

class FailureKind(str,Enum): RESOURCE='resource'; GEOMETRY='geometry'; CORRECTNESS='correctness'; CONFIG='config'; IO='io'
@dataclass
class Failure:
    kind: FailureKind; message: str; recoverable: bool; fallback: str='full'; traceback_text: str=''

class RecoveryManager:
    def __init__(self): self.failures=[]; self.fallbacks=0
    def capture(self,kind,error,recoverable=True,fallback='full'):
        failure=Failure(kind,str(error),recoverable,fallback,traceback.format_exc()); self.failures.append(failure); return failure
    def should_fallback(self,failure): return failure.recoverable and bool(failure.fallback)
    def fallback_mode(self,failure):
        if not self.should_fallback(failure): raise RuntimeError(failure.message)
        self.fallbacks+=1; return failure.fallback
    def clear(self): self.failures.clear(); self.fallbacks=0
    def report(self): return {'failures':[f.__dict__ for f in self.failures],'fallbacks':self.fallbacks,'healthy':not self.failures}
    def has_kind(self,kind): return any(f.kind==kind for f in self.failures)
    def recoverable_count(self): return sum(1 for f in self.failures if f.recoverable)
    def last(self): return self.failures[-1] if self.failures else None
    def require_clean(self):
        if self.failures: raise RuntimeError('recovery failures remain')
        return True
    def failure_count(self): return len(self.failures)
    def fallback_count(self): return self.fallbacks
    def has_failures(self): return bool(self.failures)
    def retry(self, failure, operation, *args, **kwargs):
        if not self.should_fallback(failure):
            raise RuntimeError(failure.message)
        self.fallbacks += 1
        return operation(*args, **kwargs)
    def recover_all(self, operation, values):
        results=[]
        for value in values:
            result,error=self.guard(operation,value)
            if error is None: results.append(result)
        return results
    def error_kinds(self): return tuple(sorted({failure.kind.value for failure in self.failures}))
    def guard(self,fn,*args,**kwargs):
        try: return fn(*args,**kwargs),None
        except MemoryError as error: return None,self.capture(FailureKind.RESOURCE,error)
        except ValueError as error: return None,self.capture(FailureKind.CONFIG,error)
        except Exception as error: return None,self.capture(FailureKind.GEOMETRY,error)
