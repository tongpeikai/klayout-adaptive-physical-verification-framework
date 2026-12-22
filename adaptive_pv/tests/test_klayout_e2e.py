import klayout.db as db
from adaptive_pv.analyzer import HierarchicalAnalyzer
from adaptive_pv.verify import Verifier
def make_layout():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0)
    c.shapes(li).insert(db.Box(0,0,100,100)); c.shapes(li).insert(db.Box(120,0,220,100))
    return l,li
def test_real_layout_and_spacing():
    l,li=make_layout(); assert HierarchicalAnalyzer().analyze(l)['TOP']['shapes']==2
    v=Verifier(min_spacing=30).verify(l,li); assert len(v)==1 and v[0].rule=='min_spacing'
def test_real_gds_and_oasis_roundtrip(tmp_path):
    l,li=make_layout(); g=tmp_path/'x.gds'; o=tmp_path/'x.oas'; l.write(str(g)); l.write(str(o))
    for p in (g,o):
        q=db.Layout(); q.read(str(p)); assert q.top_cell().shapes(q.layer(1,0)).size()==2
def test_native_region_local_check():
    l,li=make_layout(); assert len(Verifier(min_spacing=30).verify_region(l,li,(0,-1,220,101)))==1
def test_native_overlap_rule():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0)
    c.shapes(li).insert(db.Box(0,0,100,100)); c.shapes(li).insert(db.Box(50,0,150,100))
    assert len(Verifier(overlap=True).verify(l,li)) >= 1
def test_single_polygon_is_not_reported_as_overlap():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); c.shapes(li).insert(db.Box(0,0,100,100))
    assert Verifier(overlap=True).verify(l,li)==[]

def test_hierarchical_instance_transform_reaches_verifier():
    l=db.Layout(); child=l.create_cell('CHILD'); top=l.create_cell('TOP'); li=l.layer(1,0)
    child.shapes(li).insert(db.Box(0,0,100,100))
    top.insert(db.CellInstArray(child.cell_index(), db.Trans(0,False,120,0)))
    top.shapes(li).insert(db.Box(240,0,340,100))
    violations=Verifier(min_spacing=30).verify(l,li)
    assert any(v.rule=='min_spacing' and v.x >= 220 for v in violations)

def test_nested_array_and_mirror_geometry_is_recursive():
    l=db.Layout(); leaf=l.create_cell('LEAF'); mid=l.create_cell('MID'); top=l.create_cell('TOP'); li=l.layer(1,0)
    leaf.shapes(li).insert(db.Box(0,0,10,10))
    mid.insert(db.CellInstArray(leaf.cell_index(), db.Trans(0,True,40,0), db.Vector(20,0), db.Vector(0,0), 2, 1))
    top.insert(db.CellInstArray(mid.cell_index(), db.Trans(0,False,100,0)))
    assert len(db.Region(top.begin_shapes_rec(li))) == 2

def test_cross_partition_boundary_is_checked_with_halo():
    l,li=make_layout(); top=l.top_cell(); bb=top.bbox()
    from adaptive_pv.partition import AdaptivePartitioner
    tiles=AdaptivePartitioner(target_objects=1, halo=30).partition((bb.left,bb.bottom,bb.right,bb.top), 2)
    assert len(tiles)==2
    assert any(t.expanded[2] >= 120 and t.expanded[0] <= 120 for t in tiles)
    full=Verifier(min_spacing=30).verify(l,li)
    from adaptive_pv.violations import deduplicate
    tiled=deduplicate([v for t in tiles for v in Verifier(min_spacing=30).verify_region(l,li,t.expanded)], quantum=50)
    # Native clipping changes the reported edge midpoint along the partition
    # axis; rule/layer and the invariant global separation coordinate must
    # remain identical, with one deduplicated boundary violation.
    assert [(v.rule,v.layer,v.x) for v in tiled] == [(v.rule,v.layer,v.x) for v in full]
