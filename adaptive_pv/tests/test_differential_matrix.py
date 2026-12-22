import pytest
import klayout.db as db
from adaptive_pv.verify import Verifier
from adaptive_pv.engine import VerificationEngine

@pytest.mark.parametrize('gap', [5,10,15,20,25,30,35,40,50,60])
@pytest.mark.parametrize('layer', [1,2,3])
def test_native_vs_engine_matrix(gap, layer):
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(layer,0)
    c.shapes(li).insert(db.Box(0,0,40,40)); c.shapes(li).insert(db.Box(40+gap,0,80+gap,40))
    v=Verifier(min_spacing=30); e=VerificationEngine(v,li,target_objects=1,halo=30); e.prepare(l)
    full=sorted((x.rule,x.layer,x.x,x.y) for x in v.verify(l,li))
    part=sorted((x.rule,x.layer,x.x,x.y) for x in e.partitioned(l))
    assert part == full

@pytest.mark.parametrize('operation', ['add','delete','move'])
def test_edit_operation_reaches_native_result(operation):
    from adaptive_pv.incremental import LayoutEdit, apply_edits
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); c.shapes(li).insert(db.Box(0,0,10,10))
    edit=LayoutEdit(operation,(0,0,10,10),'TOP',(20,0,30,10)) if operation=='move' else LayoutEdit(operation,(20,0,30,10) if operation=='add' else (0,0,10,10),'TOP')
    apply_edits(l,li,[edit])
    assert c.shapes(li).size() == (2 if operation=='add' else 1 if operation=='move' else 0)
