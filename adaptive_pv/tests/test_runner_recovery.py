from adaptive_pv.runner import RunOptions,VerificationRunner
from adaptive_pv.recovery import RecoveryManager,FailureKind
def test_runner_options_and_recovery():
    assert RunOptions(mode='incremental',repeats=2).validate().mode=='incremental'; manager=RecoveryManager(); value,error=manager.guard(lambda:1); assert value==1 and error is None
    value,error=manager.guard(lambda: (_ for _ in ()).throw(ValueError('bad'))); assert value is None and manager.fallback_mode(error)=='full' and manager.report()['fallbacks']==1
