from adaptive_pv.cost import CostModel
from adaptive_pv.policies import VerificationPolicy
def test_cost_model_budget_and_policy_fallback():
    model=CostModel(); cost=model.estimate(10,100,2,1); assert cost>0 and model.safe(cost,cost); assert model.report([1,2,3])['p95']==3
    policy=VerificationPolicy(budget=10); assert policy.choose('incremental',False,1).mode=='full'; assert policy.choose('full',True,11).reason=='budget'; assert policy.differential(False).mode=='full'
