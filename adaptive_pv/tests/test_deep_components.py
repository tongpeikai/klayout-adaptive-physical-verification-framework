import klayout.db as db
from adaptive_pv.analysis import LayoutAnalyzer
from adaptive_pv.pipeline import PipelineConfig,PipelineState,Mode
from adaptive_pv.results import ViolationSet,DifferentialReport
from adaptive_pv.violations import Violation

def test_layout_analyzer_reverse_index_and_hotspots():
    l=db.Layout(); leaf=l.create_cell('LEAF'); top=l.create_cell('TOP'); li=l.layer(1,0); leaf.shapes(li).insert(db.Box(0,0,2,2)); top.insert(db.CellInstArray(leaf.cell_index(),db.Trans(0,False,10,0)))
    a=LayoutAnalyzer(l); reports=a.analyze(); assert a.build_reverse_index()['LEAF']==['TOP']; assert 'TOP' in a.impact_of_edit('LEAF'); assert a.hotspots()
def test_pipeline_state_limits_and_stage_report():
    cfg=PipelineConfig(mode=Mode.PARTITIONED,target_objects=2); state=PipelineState(cfg); state.transition('analyze'); assert state.snapshot()['phase']=='analyze'; assert cfg.to_dict()['mode']=='partitioned'
def test_violation_set_diff_and_reports(tmp_path):
    left=ViolationSet([Violation('spacing',1,10,10,geometry=(0,0,1,1))]); right=ViolationSet([Violation('spacing',1,10,10,geometry=(0,0,1,1))]); report=DifferentialReport(left,right); assert report.equal and report.summary()['reference_count']==1; left.to_json(tmp_path/'v.json'); left.to_csv(tmp_path/'v.csv')
