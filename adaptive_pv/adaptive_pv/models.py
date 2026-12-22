"""Small state models shared by schedulers, caches, and result merging."""
from dataclasses import dataclass,field
from enum import Enum
import time

class TaskState(str,Enum): QUEUED='queued'; RUNNING='running'; DONE='done'; FAILED='failed'; CANCELLED='cancelled'
@dataclass
class VerificationTask:
    task_id: str; bbox: tuple; layer: int; cost: int; state: TaskState=TaskState.QUEUED; attempts: int=0; error: str=''; result: object=None
    def start(self): self.state=TaskState.RUNNING; self.attempts+=1; return self
    def complete(self,result): self.result=result; self.state=TaskState.DONE; return result
    def fail(self,error): self.error=str(error); self.state=TaskState.FAILED; return self
    def cancel(self): self.state=TaskState.CANCELLED; return self
    def terminal(self): return self.state in {TaskState.DONE,TaskState.FAILED,TaskState.CANCELLED}
    def retryable(self,limit=2): return self.state==TaskState.FAILED and self.attempts<limit
    def describe(self): return {'task_id':self.task_id,'state':self.state.value,'cost':self.cost,'attempts':self.attempts,'error':self.error}
    def ready(self): return self.state==TaskState.QUEUED
    def duration(self): return getattr(self,'wall_s',0)

class TaskGraph:
    def __init__(self): self.tasks={}; self.edges={}
    def add(self,task):
        if task.task_id in self.tasks: raise ValueError('duplicate task')
        self.tasks[task.task_id]=task; self.edges.setdefault(task.task_id,set()); return task
    def depend(self,task,prerequisite):
        if task not in self.tasks or prerequisite not in self.tasks: raise KeyError(task)
        self.edges[task].add(prerequisite); return self
    def ready(self): return [task for name,task in self.tasks.items() if task.state==TaskState.QUEUED and all(self.tasks[parent].state==TaskState.DONE for parent in self.edges[name])]
    def failed(self): return [task for task in self.tasks.values() if task.state==TaskState.FAILED]
    def completed(self): return [task for task in self.tasks.values() if task.state==TaskState.DONE]
    def cancel_dependents(self,name):
        changed=[]
        for task,parents in self.edges.items():
            if name in parents and self.tasks[task].state==TaskState.QUEUED: self.tasks[task].cancel(); changed.append(task)
        return changed
    def progress(self): return len(self.completed())/max(1,len(self.tasks))
    def validate(self):
        for name,parents in self.edges.items():
            if name in parents: return False
        return True
    def snapshot(self): return {name:{'state':task.state.value,'attempts':task.attempts,'cost':task.cost} for name,task in self.tasks.items()}
    def task_ids(self): return tuple(sorted(self.tasks))
    def task_cost(self): return sum(task.cost for task in self.tasks.values())
    def cancelled(self): return [task for task in self.tasks.values() if task.state==TaskState.CANCELLED]
    def reset(self):
        for task in self.tasks.values(): task.state=TaskState.QUEUED; task.error=''; task.result=None
    def describe(self): return {'tasks':len(self.tasks),'edges':sum(len(x) for x in self.edges.values()),'progress':self.progress(),'valid':self.validate()}
    def queue_length(self): return len(self.ready())
    def terminal(self): return all(task.terminal() for task in self.tasks.values())
    def has_errors(self): return bool(self.failed())
    def total_cost(self): return sum(task.cost for task in self.tasks.values())
    def pending_cost(self): return sum(task.cost for task in self.tasks.values() if not task.terminal())
    def next(self): return sorted(self.ready(),key=lambda task:(task.cost,task.task_id))[0] if self.ready() else None
    def mark_all_cancelled(self):
        for task in self.tasks.values():
            if not task.terminal(): task.cancel()
    def failure_messages(self): return tuple(task.error for task in self.failed())

@dataclass
class BudgetWindow:
    limit: int; used: int=0; released: int=0
    def reserve(self,cost):
        if cost<0 or self.used+cost>self.limit: return False
        self.used+=cost; return True
    def release(self,cost): self.used=max(0,self.used-cost); self.released+=cost
    def remaining(self): return self.limit-self.used
    def reset(self): self.used=0; self.released=0
    def exhausted(self): return self.remaining()<=0
    def utilization(self): return self.used/max(1,self.limit)
    def snapshot(self): return {'limit':self.limit,'used':self.used,'released':self.released,'remaining':self.remaining(),'utilization':self.utilization()}
    def can_reserve(self,cost): return cost>=0 and self.used+cost<=self.limit
    def reserve_many(self,costs):
        total=sum(costs)
        if not self.reserve(total): return False
        return True
    def release_all(self): self.released+=self.used; self.used=0
    def over_budget(self,cost): return self.used+cost>self.limit
    def reserve_or_raise(self,cost):
        if not self.reserve(cost): raise MemoryError('resource budget exceeded')
        return cost
    def released_total(self): return self.released
    def available(self): return self.remaining()>0
