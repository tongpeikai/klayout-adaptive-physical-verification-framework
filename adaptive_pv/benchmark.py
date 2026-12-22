import argparse,json,statistics,time,os,sys
import klayout.db as db
from adaptive_pv.verify import Verifier
from adaptive_pv.engine import VerificationEngine
from adaptive_pv.incremental import Change
def rss_kb():
 try:
  import psutil; return psutil.Process(os.getpid()).memory_info().rss//1024
 except ImportError: return None
def run(fn,repeats,detail=None):
 fn(); vals=[]; peak=0; details=[]
 for _ in range(repeats):
  t=time.perf_counter(); fn(); vals.append(time.perf_counter()-t); peak=max(peak,rss_kb() or 0); details.append(detail() if detail else {})
 ordered=sorted(vals); p95=statistics.quantiles(ordered,n=20,method='inclusive')[18] if len(ordered)>1 else ordered[0]
 return {'p50_s':statistics.median(vals),'p95_s':p95,'samples_s':vals,'peak_rss_kb':peak,'details':details}
def main():
 p=argparse.ArgumentParser(); p.add_argument('--layout',required=True); p.add_argument('--layer',type=int,default=0); p.add_argument('--spacing',type=int,default=30); p.add_argument('--repeats',type=int,default=5); p.add_argument('--output',default='results.json'); a=p.parse_args()
 l=db.Layout(); t=time.perf_counter(); l.read(a.layout); read_s=time.perf_counter()-t
 layer=a.layer if a.layer in l.layer_indices() else next(iter(l.layer_indices()))
 v=Verifier(min_spacing=a.spacing); engine=VerificationEngine(v,layer,target_objects=1,halo=a.spacing); stats=engine.prepare(l); bb=l.top_cell().bbox()
 baseline=lambda: engine.full(l); base=baseline(); optimized=lambda: engine.partitioned(l); opt=optimized()
 changed=Change((bb.left,bb.bottom,(bb.left+bb.right)//2,bb.top),'TOP'); local=engine.dependencies.affected_bbox('TOP',changed.bbox,a.spacing)
 incremental=lambda: engine.incremental(l,[changed]); ir=incremental(); canon=lambda xs: sorted((x.rule,x.layer,x.x,x.y) for x in xs)
 full_area=max(1,(bb.right-bb.left)*(bb.top-bb.bottom)); lx=max(bb.left,local[0]); ly=max(bb.bottom,local[1]); rx=min(bb.right,local[2]); ry=min(bb.top,local[3]); checked=max(0,rx-lx)*max(0,ry-ly)
 result={'command':' '.join(sys.argv),'layout':a.layout,'read_s':read_s,'cells':len(stats),'baseline':run(baseline,a.repeats),'optimized':run(optimized,a.repeats),'incremental':run(incremental,a.repeats,lambda:{'incremental_execution_s':engine.incremental_execution_s,'correctness_check_s':engine.correctness_check_s,'fallback_s':engine.fallback_s,'fallbacks':getattr(engine,'incremental_fallbacks',0)}),'cache_hit_rate':engine.cache.hit_rate,'checked_region_fraction':min(1.0,checked/full_area),'deduplicated':0,'result_sets_equal':canon(base)==canon(opt)==canon(ir)}
 if a.output.lower().endswith('.csv'):
  import csv
  with open(a.output,'w',newline='') as f:
   w=csv.writer(f); w.writerow(['mode','p50_s','p95_s','peak_rss_kb'])
   for mode in ('baseline','optimized','incremental'): w.writerow([mode,result[mode]['p50_s'],result[mode]['p95_s'],result[mode]['peak_rss_kb']])
 else:
  with open(a.output,'w') as f: json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))
if __name__=='__main__': main()
