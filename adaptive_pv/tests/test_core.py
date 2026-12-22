from adaptive_pv.partition import AdaptivePartitioner
from adaptive_pv.cache import GeometryCache
from adaptive_pv.violations import Violation,deduplicate
from adaptive_pv.scheduler import ResourceScheduler
from adaptive_pv.incremental import IncrementalVerifier,Change
from adaptive_pv.metrics import Metrics
import json, time
def test_partition_halo():
    t=AdaptivePartitioner(target_objects=1,halo=10).partition((0,0,100,100),4); assert len(t)==4 and t[0].expanded[0]==-10
def test_cache_lru_invalidation():
    c=GeometryCache(1); c.put(('a',),1); assert c.get(('a',))==1; c.put(('b',),2); assert c.get(('a',)) is None; c.invalidate(('b',)); assert c.get(('b',)) is None
def test_dedupe_and_bounded_scheduler():
    assert len(deduplicate([Violation('x',1,2,3),Violation('x',1,2,3)]))==1
    s=ResourceScheduler(max_queue=1,budget=2); assert s.submit(2,lambda:7); assert not s.submit(1,lambda:8); assert s.run()==[7]
def test_incremental_conservative_fallback_and_halo():
    v=IncrementalVerifier(5); assert v.requires_full_check([Change((0,0,10,10))])
    assert v.affected_region([Change((0,0,10,10))], {}) == [(-5,-5,15,15)]
    assert v.checked_regions([Change((0,0,10,10), 'TOP'), Change((20,20,30,30), 'TOP')], {}) == [(-5,-5,35,35)]
def test_incremental_result_update_and_full_fallback():
    import klayout.db as db
    from adaptive_pv.verify import Verifier
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); c.shapes(li).insert(db.Box(0,0,10,10)); c.shapes(li).insert(db.Box(20,0,30,10))
    v=Verifier(min_spacing=15); full=v.verify(l,li); iv=IncrementalVerifier(15)
    local, fallback=iv.verify(v,l,li,[Change((0,0,10,10))],full,{})
    assert not fallback and sorted((x.rule,x.x,x.y) for x in local)==sorted((x.rule,x.x,x.y) for x in full)
    _, fallback=iv.verify(v,l,li,[Change((0,0,10,10))],full,None); assert fallback
def test_scheduler_workers_and_metrics_reports(tmp_path):
    s=ResourceScheduler(workers=2, max_queue=4, budget=4)
    for i in range(4): assert s.submit(1, lambda x=i: x)
    assert sorted(s.run()) == [0,1,2,3]
    m=Metrics()
    with m.time('geometry'): time.sleep(0.001)
    m.finish(); out=tmp_path/'metrics.json'; m.write(out)
    assert json.loads(out.read_text())['timings']['geometry'] > 0
    csv_out=tmp_path/'metrics.csv'; m.write(csv_out); assert 'metric,value' in csv_out.read_text()
