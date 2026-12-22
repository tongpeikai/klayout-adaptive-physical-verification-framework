from adaptive_pv.models import VerificationTask,TaskGraph,TaskState,BudgetWindow
def test_task_graph_dependency_and_budget():
    graph=TaskGraph(); a=graph.add(VerificationTask('a',(0,0,1,1),0,1)); b=graph.add(VerificationTask('b',(1,0,2,1),0,1)); graph.depend('b','a'); assert [x.task_id for x in graph.ready()]==['a']; a.complete([]); assert [x.task_id for x in graph.ready()]==['b']; assert graph.validate()
    budget=BudgetWindow(3); assert budget.reserve(2); budget.release(2); assert budget.remaining()==3
