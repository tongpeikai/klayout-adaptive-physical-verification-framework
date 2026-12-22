import heapq
from itertools import count
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
@dataclass
class TaskResult:
    task_id: int; value: object=None; error: Exception=None; cost: int=0
class ResourceScheduler:
    def __init__(self, workers=2, max_queue=256, budget=10**9): self.workers=workers; self.max_queue=max_queue; self.budget=budget; self._q=[]; self.used=0; self._sequence=count()
    def submit(self, cost, fn, *args, task_id=None):
        if len(self._q)>=self.max_queue or self.used+cost>self.budget: return False
        heapq.heappush(self._q,(cost,next(self._sequence),fn,args,task_id)); self.used+=cost; return True
    def run(self):
        jobs=[]
        while self._q:
            cost,_,fn,args,task_id=heapq.heappop(self._q); jobs.append((cost,fn,args,task_id))
        try:
            with ThreadPoolExecutor(max_workers=max(1,self.workers)) as pool:
                futures=[pool.submit(fn,*args) for _,fn,args,_ in jobs]; results=[]
                for (cost,_,_,task_id),future in zip(jobs,futures):
                    try: results.append(TaskResult(task_id,future.result(),None,cost))
                    except Exception as error: results.append(TaskResult(task_id,None,error,cost))
                failures=[r for r in results if r.error]
                if failures: raise RuntimeError('scheduled task failed') from failures[0].error
                return [r.value for r in sorted(results,key=lambda r:(r.task_id is None,r.task_id))]
        finally:
            self.used-=sum(cost for cost,_,_,_ in jobs)
    def cancel_pending(self):
        cancelled=len(self._q); self._q.clear(); self.used=0; return cancelled
    def estimate_cost(self,bbox,objects=1): return max(1,(bbox[2]-bbox[0])*(bbox[3]-bbox[1])*max(1,objects))
    def snapshot(self): return {'queued':len(self._q),'used':self.used,'budget':self.budget,'workers':self.workers,'max_queue':self.max_queue}
    def can_accept(self,cost): return len(self._q)<self.max_queue and self.used+cost<=self.budget
    def pending_cost(self): return sum(item[0] for item in self._q)
    def queued_ids(self): return tuple(item[4] for item in self._q)
    def drain(self): return self.run()
    def reset(self): self.cancel_pending(); self._sequence=count()
    def budget_remaining(self): return self.budget-self.used
    def queue_full(self): return len(self._q)>=self.max_queue
    def task_count(self): return len(self._q)
    def accepted(self): return self.used>0 or bool(self._q)
    def empty(self): return not self._q
    def available_workers(self): return self.workers
    def valid(self): return self.workers>=1 and self.max_queue>=1 and self.budget>=1
    def dispatch_one(self):
        if not self._q: return []
        cost,_,fn,args,task_id=heapq.heappop(self._q); self.used-=cost
        try: return [fn(*args)]
        except Exception as error: raise RuntimeError('scheduled task failed') from error
