import klayout.db as db
from adaptive_pv.operations import GeometrySnapshotBuilder,diff_snapshots,EditPlanner,VersionLedger
from adaptive_pv.diagnostics import TaskTrace,ResourceLedger,RegressionMonitor,CorrectnessGate
def test_snapshot_diff_and_edit_planner():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); c.shapes(li).insert(db.Box(0,0,10,10)); old=GeometrySnapshotBuilder(l).build(1); c.shapes(li).insert(db.Box(30,0,40,10)); new=GeometrySnapshotBuilder(l).build(2); change=diff_snapshots(old,new); assert len(change.added)==1 and change.version_after==2; assert EditPlanner(5).area_fraction(EditPlanner(5).regions(change),(0,0,40,10))>0
def test_version_ledger_and_diagnostics():
    ledger=VersionLedger(); assert ledger.next('add')==1; ledger.invalidate(['TOP']); assert ledger.snapshot()['version']==1
    trace=TaskTrace('t',cost=2); trace.start(); trace.finish(); assert trace.state=='done'; resources=ResourceLedger(limit_kb=100,budget=3); assert resources.reserve(2,'t'); resources.release(2,'t'); assert resources.gate()
    monitor=RegressionMonitor(); monitor.set_baseline('geometry',1); monitor.observe('geometry',1.1); assert not monitor.has_regression(); gate=CorrectnessGate(); assert gate.check('set',('a',),('a',)); assert gate.require()
