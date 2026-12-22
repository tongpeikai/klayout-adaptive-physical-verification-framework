"""Cost models for bounded verification scheduling."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Cost:
    objects: int; area: int; layers: int; depth: int=0
    @property
    def geometry(self): return max(1,self.objects)*max(1,self.layers)*max(1,self.area//100+1)
    @property
    def hierarchy(self): return max(1,self.depth+1)*max(1,self.objects)
    @property
    def total(self): return self.geometry+self.hierarchy

class CostModel:
    def __init__(self,object_weight=1,area_weight=1,layer_weight=10,depth_weight=5): self.object_weight=object_weight; self.area_weight=area_weight; self.layer_weight=layer_weight; self.depth_weight=depth_weight
    def estimate(self,objects,area,layers=1,depth=0): return Cost(objects,area,layers,depth).total
    def tile(self,tile,objects=1,layers=1):
        area=(tile.x1-tile.x0)*(tile.y1-tile.y0); return self.estimate(objects,area,layers)
    def prioritize(self,tasks): return sorted(tasks,key=lambda task:(getattr(task,'cost',0),getattr(task,'task_id','')))
    def budget_plan(self,costs,budget):
        selected=[]; used=0
        for index,cost in enumerate(costs):
            if used+cost>budget: break
            selected.append(index); used+=cost
        return selected,used
    def normalize(self,cost,minimum=1,maximum=None):
        value=max(minimum,int(cost)); return min(value,maximum) if maximum else value
    def estimate_memory(self,objects,bytes_per_object=96): return max(0,objects)*bytes_per_object
    def safe(self,cost,budget): return 0<=cost<=budget
    def report(self,costs):
        if not costs: return {'count':0,'total':0,'mean':0,'max':0}
        return {'count':len(costs),'total':sum(costs),'mean':sum(costs)/len(costs),'max':max(costs),'p95':sorted(costs)[min(len(costs)-1,math.ceil(.95*len(costs))-1)]}
    def scale(self,cost,factor): return max(1,int(cost*factor))
    def combine(self,*costs): return sum(costs)
    def split(self,cost,parts): return [cost//parts+(1 if index<cost%parts else 0) for index in range(parts)] if parts>0 else []
    def density_cost(self,objects,area): return self.estimate(objects,area,1)
    def cost_vector(self,objects,area,layers,depth): return {'geometry':Cost(objects,area,layers,depth).geometry,'hierarchy':Cost(objects,area,layers,depth).hierarchy,'total':Cost(objects,area,layers,depth).total}
    def classify(self,cost,budget): return 'safe' if cost<=budget*.5 else 'near_limit' if cost<=budget else 'over_budget'
    def average(self,costs): return sum(costs)/len(costs) if costs else 0
    def percentile(self,costs,p=.95):
        if not costs: return 0
        ordered=sorted(costs); return ordered[min(len(ordered)-1,max(0,int(p*len(ordered))-1))]
