import json
import klayout.db as db
from adaptive_pv.spatial import Rect,IndexedObject,SpatialIndex,DensityPartitioner
from adaptive_pv.rules import Rule,RuleSet,NativeRuleEngine
from adaptive_pv.attribution import Attribution,Sample,compare
from adaptive_pv.graph import CellDAG
from adaptive_pv.transactions import LayoutTransaction,EditJournal

def test_spatial_index_insert_query_remove_and_density():
    index=SpatialIndex(Rect(0,0,100,100),bucket=1); a=IndexedObject('a',Rect(1,1,10,10),1); b=IndexedObject('b',Rect(50,50,60,60),2)
    assert index.insert(a) and index.insert(b); assert [x.key for x in index.query((0,0,20,20))]==['a']; assert index.remove('a')==1; assert index.density()>=0
def test_density_partition_is_deterministic_and_owned():
    objs=[IndexedObject(str(i),Rect(i*5,0,i*5+2,2)) for i in range(20)]; p=DensityPartitioner(target_load=2,min_size=2,halo=3); a=p.partition((0,0,100,10),objs); b=p.partition((0,0,100,10),objs)
    assert a==b and p.owner(1,1,a) is not None and all(core.intersects(Rect(0,0,100,10)) for _,core,_ in a)
def test_rule_set_config_and_native_area_rule(tmp_path):
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); rules=RuleSet([Rule('small','area',li,200)]); path=tmp_path/'r.json'; path.write_text(json.dumps(rules.to_dict())); assert RuleSet.from_json(path).halo()==200
    c.shapes(li).insert(db.Box(0,0,10,10)); assert len(NativeRuleEngine(rules).run(l))==1
def test_attribution_percentile_gate_and_differential(tmp_path):
    a=Attribution(memory_limit_kb=100); a.record(Sample('full',1.0,50)); a.record(Sample('full',2.0,60)); assert a.summary('full')['p95_s']==1.95 and a.gate(60) and not a.gate(101)
    assert compare([],[])['equal']; out=tmp_path/'a.json'; a.write(out); assert 'summaries' in json.loads(out.read_text())
def test_transaction_commit_rollback_and_journal():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0)
    with LayoutTransaction(l,li) as transaction: transaction.add_box('TOP',(0,0,10,10)); assert transaction.has_changes()
    assert c.shapes(li).size()==1; journal=EditJournal(); journal.append(transaction.records); assert journal.count('add')==1
    with LayoutTransaction(l,li) as transaction: transaction.add_box('TOP',(20,0,30,10)); transaction.rollback()
    assert c.shapes(li).size()==1
def test_cell_dag_paths_and_impact():
    l=db.Layout(); leaf=l.create_cell('LEAF'); mid=l.create_cell('MID'); top=l.create_cell('TOP'); leaf.shapes(l.layer(1,0)).insert(db.Box(0,0,1,1)); mid.insert(db.CellInstArray(leaf.cell_index(),db.Trans(0,False,10,0))); top.insert(db.CellInstArray(mid.cell_index(),db.Trans(0,False,20,0)))
    graph=CellDAG.from_layout(l); assert graph.topological()==['TOP','MID','LEAF']; assert graph.paths('TOP')[-1]==('TOP','MID','LEAF'); assert 'TOP' in graph.impact('LEAF') and graph.validate()
