from collections import OrderedDict
class GeometryCache:
    def __init__(self, capacity=256, byte_budget=None): self.capacity=capacity; self.byte_budget=byte_budget; self._d=OrderedDict(); self._bytes=0; self.hits=self.misses=0; self.generation=0
    def get(self,key):
        if key in self._d: self.hits+=1; self._d.move_to_end(key); return self._d[key][0]
        self.misses+=1; return None
    def put(self,key,value,size=None):
        import sys
        if key in self._d: self._bytes-=self._d[key][1]
        n=max(1,size if size is not None else sys.getsizeof(value)); self._d[key]=(value,n); self._bytes+=n; self._d.move_to_end(key)
        while len(self._d)>self.capacity or (self.byte_budget is not None and self._bytes>self.byte_budget):
            _,(_, old)=self._d.popitem(last=False); self._bytes-=old
    def invalidate(self, prefix=None):
        if prefix is None: self._d.clear()
        else:
            for k in list(self._d):
                if k[:len(prefix)]==prefix: self._bytes-=self._d[k][1]; del self._d[k]
        self.generation+=1
    @property
    def hit_rate(self): return self.hits/(self.hits+self.misses) if self.hits+self.misses else 0.0
    @property
    def bytes_used(self): return self._bytes
    def invalidate_dependency(self, changed_cells, dependencies):
        affected=set(changed_cells)
        for cell in changed_cells:
            if hasattr(dependencies,'ancestors'): affected.update(dependencies.ancestors(cell))
        removed=0
        for key in list(self._d):
            if any(str(cell) in repr(key) for cell in affected):
                self._bytes-=self._d[key][1]; del self._d[key]; removed+=1
        self.generation+=1; return removed
    def snapshot(self): return {'entries':len(self._d),'bytes_used':self._bytes,'capacity':self.capacity,'byte_budget':self.byte_budget,'hits':self.hits,'misses':self.misses,'generation':self.generation,'hit_rate':self.hit_rate}
    def __len__(self): return len(self._d)
    def clear(self): self.invalidate(); self.hits=0; self.misses=0
    def contains(self,key): return key in self._d
    def keys(self): return tuple(self._d.keys())
    def values(self): return tuple(item[0] for item in self._d.values())
    def oldest(self): return next(iter(self._d),None)
    def newest(self): return next(reversed(self._d),None) if self._d else None
    def age_order(self): return list(self._d.keys())
    def utilization(self): return len(self._d)/max(1,self.capacity)
    def budget_utilization(self): return self._bytes/self.byte_budget if self.byte_budget else 0.0
    def touch(self,key):
        if key not in self._d: return False
        self._d.move_to_end(key); return True
    def remove(self,key):
        if key not in self._d: return False
        self._bytes-=self._d[key][1]; del self._d[key]; return True
    def stats(self): return {'hits':self.hits,'misses':self.misses,'entries':len(self),'bytes':self._bytes,'hit_rate':self.hit_rate,'utilization':self.utilization()}
    def valid(self): return self.capacity>0 and (self.byte_budget is None or self.byte_budget>0)
    def record_hit(self): self.hits+=1
    def record_miss(self): self.misses+=1
    def has_capacity(self,size): return self.byte_budget is None or size<=self.byte_budget
    def evict_until(self,size):
        while self.byte_budget is not None and self._bytes+size>self.byte_budget and self._d:
            _,(_, old)=self._d.popitem(last=False); self._bytes-=old
        return self._bytes+size<=self.byte_budget if self.byte_budget is not None else True
    def key_for(self,cell,layer,transform,version,rule): return (cell,layer,repr(transform),version,rule)
    def generation_key(self,base): return tuple(base)+(self.generation,)
    def dependency_keys(self,cell,dependencies): return [key for key in self._d if cell in repr(key) or any(parent in repr(key) for parent in getattr(dependencies,'ancestors',lambda _:[]) (cell))]
    def remove_dependency(self,cell,dependencies):
        keys=self.dependency_keys(cell,dependencies)
        for key in keys: self.remove(key)
        self.generation+=1; return len(keys)
