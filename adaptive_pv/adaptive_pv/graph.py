"""Hierarchy DAG queries and propagated complexity metrics."""
from dataclasses import dataclass, field
from collections import defaultdict, deque

@dataclass
class Node:
    name: str; local_shapes: int=0; local_area: float=0.0; instances: int=0; children: dict=field(default_factory=dict)
    parents: set=field(default_factory=set)
    def add_child(self,name,count=1): self.children[name]=self.children.get(name,0)+count; self.instances+=count

class CellDAG:
    def __init__(self): self.nodes={}; self.paths_cache={}
    def node(self,name):
        if name not in self.nodes: self.nodes[name]=Node(name)
        return self.nodes[name]
    @classmethod
    def from_layout(cls,layout):
        graph=cls()
        for cell in layout.each_cell():
            node=graph.node(cell.name); node.local_shapes=sum(cell.shapes(layer).size() for layer in layout.layer_indices())
            b=cell.bbox(); node.local_area=max(0,(b.right-b.left)*(b.top-b.bottom))
            for inst in cell.each_inst():
                child=layout.cell(inst.cell_index); node.add_child(child.name); graph.node(child.name).parents.add(cell.name)
        return graph
    def roots(self): return sorted(name for name,node in self.nodes.items() if not node.parents)
    def leaves(self): return sorted(name for name,node in self.nodes.items() if not node.children)
    def topological(self):
        indegree={n:len(node.parents) for n,node in self.nodes.items()}; queue=deque(sorted(n for n,v in indegree.items() if v==0)); result=[]
        while queue:
            name=queue.popleft(); result.append(name)
            for child in sorted(self.nodes[name].children):
                indegree[child]-=1
                if indegree[child]==0: queue.append(child)
        if len(result)!=len(self.nodes): raise ValueError('cell hierarchy contains a cycle')
        return result
    def paths(self,root):
        if root in self.paths_cache: return self.paths_cache[root]
        result=[]
        def walk(name,path):
            result.append(tuple(path+[name]))
            for child in sorted(self.node(name).children): walk(child,path+[name])
        walk(root,[]); self.paths_cache[root]=result; return result
    def descendants(self,name):
        seen=set(); stack=[name]
        while stack:
            current=stack.pop()
            for child in self.node(current).children:
                if child not in seen: seen.add(child); stack.append(child)
        return sorted(seen)
    def ancestors(self,name):
        seen=set(); stack=[name]
        while stack:
            current=stack.pop()
            for parent in self.node(current).parents:
                if parent not in seen: seen.add(parent); stack.append(parent)
        return sorted(seen)
    def propagated_complexity(self,name):
        node=self.node(name); return node.local_shapes+sum(count*self.propagated_complexity(child) for child,count in node.children.items())
    def impact(self,name): return sorted(set([name]+self.ancestors(name)))
    def summary(self):
        return {'nodes':len(self.nodes),'roots':self.roots(),'leaves':self.leaves(),'edges':sum(len(n.children) for n in self.nodes.values()),'topological':self.topological()}
    def edge_list(self):
        return sorted((parent,child,count) for parent,node in self.nodes.items() for child,count in node.children.items())
    def path_count(self,root): return len(self.paths(root))
    def subtree_size(self,name): return 1+sum(self.subtree_size(child) for child in self.node(name).children)
    def propagated_area(self,name):
        node=self.node(name); return node.local_area+sum(count*self.propagated_area(child) for child,count in node.children.items())
    def hot_nodes(self,limit=10): return sorted(((n,self.propagated_complexity(n)) for n in self.nodes),key=lambda x:(-x[1],x[0]))[:limit]
    def dependency_closure(self,names):
        result=set(names)
        for name in list(result): result.update(self.ancestors(name)); result.update(self.descendants(name))
        return sorted(result)
    def changed_parent_regions(self,changed,halo=0):
        output=[]
        for name,bbox in changed.items():
            x0,y0,x1,y1=bbox; output.append((name,(x0-halo,y0-halo,x1+halo,y1+halo)))
            for parent in self.ancestors(name): output.append((parent,(x0-halo,y0-halo,x1+halo,y1+halo)))
        return output
    def validate(self):
        order=self.topological(); return len(order)==len(self.nodes) and set(order)==set(self.nodes)
    def node_count(self): return len(self.nodes)
    def edge_count(self): return sum(len(node.children) for node in self.nodes.values())
    def complexity_total(self): return sum(self.propagated_complexity(name) for name in self.roots())
    def path_names(self,root): return ['/'.join(path) for path in self.paths(root)]
    def contains(self,name): return name in self.nodes
    def add_edge(self,parent,child,count=1): self.node(parent).add_child(child,count); self.node(child).parents.add(parent); self.paths_cache.clear(); return self.validate()
