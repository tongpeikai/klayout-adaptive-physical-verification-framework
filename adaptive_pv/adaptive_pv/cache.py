from collections import OrderedDict
class GeometryCache:
    def __init__(self, capacity=256): self.capacity=capacity; self._d=OrderedDict(); self.hits=self.misses=0; self.generation=0
    def get(self,key):
        if key in self._d: self.hits+=1; self._d.move_to_end(key); return self._d[key]
        self.misses+=1; return None
    def put(self,key,value):
        self._d[key]=value; self._d.move_to_end(key)
        while len(self._d)>self.capacity: self._d.popitem(last=False)
    def invalidate(self, prefix=None):
        if prefix is None: self._d.clear()
        else:
            for k in list(self._d):
                if k[:len(prefix)]==prefix: del self._d[k]
        self.generation+=1
    @property
    def hit_rate(self): return self.hits/(self.hits+self.misses) if self.hits+self.misses else 0.0
