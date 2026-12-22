import heapq
from itertools import count
from concurrent.futures import ThreadPoolExecutor
class ResourceScheduler:
    def __init__(self, workers=2, max_queue=256, budget=10**9): self.workers=workers; self.max_queue=max_queue; self.budget=budget; self._q=[]; self.used=0; self._sequence=count()
    def submit(self, cost, fn, *args):
        if len(self._q)>=self.max_queue or self.used+cost>self.budget: return False
        heapq.heappush(self._q,(cost,next(self._sequence),fn,args)); self.used+=cost; return True
    def run(self):
        jobs=[]
        while self._q:
            cost,_,fn,args=heapq.heappop(self._q); jobs.append((fn,args))
        with ThreadPoolExecutor(max_workers=max(1,self.workers)) as pool:
            futures=[pool.submit(fn,*args) for fn,args in jobs]
            return [f.result() for f in futures]
