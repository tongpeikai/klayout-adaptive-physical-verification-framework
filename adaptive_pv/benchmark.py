import argparse,json,statistics,time,os,sys
import klayout.db as db
from adaptive_pv.verify import Verifier
from adaptive_pv.analyzer import HierarchicalAnalyzer
from adaptive_pv.cache import GeometryCache
from adaptive_pv.incremental import IncrementalVerifier,Change
from adaptive_pv.partition import AdaptivePartitioner
from adaptive_pv.violations import deduplicate
def rss_kb():
 try:
  import psutil; return psutil.Process(os.getpid()).memory_info().rss//1024
 except ImportError: return None
def run(fn,repeats):
 fn(); vals=[]; peak=0
 for _ in range(repeats):
  t=time.perf_counter(); fn(); vals.append(time.perf_counter()-t); peak=max(peak,rss_kb() or 0)
 return {'p50_s':statistics.median(vals),'p95_s':sorted(vals)[max(0,int(.95*len(vals))-1)],'samples_s':vals,'peak_rss_kb':peak}
def main():
 p=argparse.ArgumentParser(); p.add_argument('--layout',required=True); p.add_argument('--layer',type=int,default=0); p.add_argument('--spacing',type=int,default=30); p.add_argument('--repeats',type=int,default=5); p.add_argument('--output',default='results.json'); a=p.parse_args()
 l=db.Layout(); t=time.perf_counter(); l.read(a.layout); read_s=time.perf_counter()-t
 layer=a.layer if a.layer in l.layer_indices() else next(iter(l.layer_indices()))
 v=Verifier(min_spacing=a.spacing); stats=HierarchicalAnalyzer().analyze(l); cache=GeometryCache(); inc=IncrementalVerifier(a.spacing)
 bb=l.top_cell().bbox(); partitioner=AdaptivePartitioner(target_objects=500,halo=a.spacing)
 tiles=partitioner.partition((bb.left,bb.bottom,bb.right,bb.top), sum(x['shapes'] for x in stats.values()))
 baseline=lambda: v.verify(l,layer)
 def optimized():
  key=('TOP',layer,a.spacing,cache.generation); old=cache.get(key)
  if old is not None: return old
  raw=[x for tile in tiles for x in v.verify_region(l,layer,tile.expanded)]
  value=deduplicate(raw)
  cache.duplicate_count=len(raw)-len(value)
  cache.put(key,value); return value
 changed=Change((bb.left,bb.bottom,(bb.left+bb.right)//2,bb.top),'TOP')
 local=inc.checked_regions([changed], {})[0]
 incremental=lambda: inc.verify(v,l,layer,[changed],base,{})[0]
 base=baseline(); opt=optimized(); ir=incremental(); canon=lambda xs: sorted((x.rule,x.layer,x.x,x.y) for x in xs)
 full_area=max(1,(bb.right-bb.left)*(bb.top-bb.bottom)); lx=max(bb.left,local[0]); ly=max(bb.bottom,local[1]); rx=min(bb.right,local[2]); ry=min(bb.top,local[3]); checked=max(0,rx-lx)*max(0,ry-ly)
 result={'command':' '.join(sys.argv),'layout':a.layout,'read_s':read_s,'cells':len(stats),'baseline':run(baseline,a.repeats),'optimized':run(optimized,a.repeats),'incremental':run(incremental,a.repeats),'cache_hit_rate':cache.hit_rate,'checked_region_fraction':min(1.0,checked/full_area),'deduplicated':getattr(cache,'duplicate_count',0),'result_sets_equal':canon(base)==canon(opt)==canon(ir)}
 if a.output.lower().endswith('.csv'):
  import csv
  with open(a.output,'w',newline='') as f:
   w=csv.writer(f); w.writerow(['mode','p50_s','p95_s','peak_rss_kb'])
   for mode in ('baseline','optimized','incremental'): w.writerow([mode,result[mode]['p50_s'],result[mode]['p95_s'],result[mode]['peak_rss_kb']])
 else:
  with open(a.output,'w') as f: json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))
if __name__=='__main__': main()
