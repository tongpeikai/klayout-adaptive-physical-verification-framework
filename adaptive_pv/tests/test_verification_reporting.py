import klayout.db as db
from adaptive_pv.rules import Rule,RuleSet
from adaptive_pv.verification import MultiLayerVerifier,VerificationOptions,ResultAccumulator
from adaptive_pv.reporting import ReportBuilder,ReleaseAudit
def test_multilayer_rule_result_and_accumulator(tmp_path):
    l=db.Layout(); c=l.create_cell('TOP'); a=l.layer(1,0); b=l.layer(2,0); c.shapes(a).insert(db.Box(0,0,10,10)); c.shapes(b).insert(db.Box(20,0,30,30))
    verifier=MultiLayerVerifier(RuleSet([Rule('small','area',a,200),Rule('space','spacing',a,15)]),VerificationOptions(layers=(a,)))
    full=verifier.verify_full(l); local=verifier.verify_region(l,(0,0,40,40)); assert full.signature()==local.signature(); accumulator=ResultAccumulator(); accumulator.add(full); assert accumulator.summary()['violations']==1
    report=ReportBuilder(); report.add_run('full',{'wall_s':1},full); report.write_json(tmp_path/'r.json'); assert report.summary()['runs']==1
def test_release_audit():
    audit=ReleaseAudit(); assert audit.check('tests',True); assert audit.passed(); assert not audit.failures()
