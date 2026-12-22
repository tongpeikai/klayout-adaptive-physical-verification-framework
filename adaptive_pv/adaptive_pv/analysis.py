"""Extended hierarchy analysis reports used by the production pipeline."""
from dataclasses import dataclass,asdict,field
from collections import defaultdict

@dataclass(frozen=True)
class InstancePath:
    cells: tuple; transforms: tuple=()
    @property
    def depth(self): return len(self.cells)
    @property
    def name(self): return '/'.join(self.cells)
    def child(self,cell,transform=None): return InstancePath(self.cells+(cell,),self.transforms+((transform,) if transform is not None else ()))

@dataclass
class LayerReport:
    layer: int; shapes: int=0; boxes: int=0; polygons: int=0; texts: int=0; area: float=0.0; bbox=None
    def update_bbox(self,bbox):
        if self.bbox is None: self.bbox=(bbox.left,bbox.bottom,bbox.right,bbox.top)
        else: self.bbox=(min(self.bbox[0],bbox.left),min(self.bbox[1],bbox.bottom),max(self.bbox[2],bbox.right),max(self.bbox[3],bbox.top))

@dataclass
class HierarchyReport:
    cell: str; local_shapes: int; instances: int; depth: int; complexity: float; layers: dict=field(default_factory=dict); paths: int=0

class LayoutAnalyzer:
    def __init__(self,layout): self.layout=layout; self.reports={}; self.reverse=defaultdict(set)
    def scan_layers(self,cell):
        reports={}
        for layer in self.layout.layer_indices():
            report=LayerReport(layer); shapes=cell.shapes(layer)
            for shape in shapes.each():
                report.shapes+=1; report.update_bbox(shape.bbox())
                if shape.is_box(): report.boxes+=1; report.area+=shape.box.area()
                elif shape.is_polygon(): report.polygons+=1; report.area+=shape.polygon.area()
                elif shape.is_text(): report.texts+=1
            if report.shapes: reports[layer]=asdict(report)
        return reports
    def build_reverse_index(self):
        self.reverse.clear()
        for cell in self.layout.each_cell():
            for instance in cell.each_inst(): self.reverse[self.layout.cell(instance.cell_index).name].add(cell.name)
        return {key:sorted(value) for key,value in self.reverse.items()}
    def paths_from(self,cell_name):
        graph={c.name:[] for c in self.layout.each_cell()}
        for cell in self.layout.each_cell():
            graph[cell.name]=[self.layout.cell(i.cell_index).name for i in cell.each_inst()]
        result=[]
        def walk(name,path):
            result.append(tuple(path+[name]))
            for child in graph.get(name,[]): walk(child,path+[name])
        walk(cell_name,[]); return result
    def analyze_cell(self,cell):
        layers=self.scan_layers(cell); instances=list(cell.each_inst()); complexity=sum(x['shapes'] for x in layers.values())+2*len(instances)
        return HierarchyReport(cell.name,sum(x['shapes'] for x in layers.values()),len(instances),len(self.paths_from(cell.name)[0])-1,complexity,layers,len(self.paths_from(cell.name)))
    def analyze(self):
        self.build_reverse_index(); self.reports={cell.name:self.analyze_cell(cell) for cell in self.layout.each_cell()}; return self.reports
    def dependency_subgraph(self,cell):
        names=set(); pending=[cell]
        while pending:
            name=pending.pop()
            if name in names: continue
            names.add(name); obj=self.layout.cell(name)
            pending.extend(self.layout.cell(i.cell_index).name for i in obj.each_inst())
        return sorted(names)
    def impact_of_edit(self,cell):
        affected={cell}; pending=[cell]
        while pending:
            name=pending.pop()
            for parent in self.reverse.get(name,()):
                if parent not in affected: affected.add(parent); pending.append(parent)
        return sorted(affected)
    def complexity_report(self):
        return {name:{'complexity':report.complexity,'depth':report.depth,'instances':report.instances,'shapes':report.local_shapes} for name,report in self.reports.items()}
    def hotspots(self,limit=10): return sorted(self.complexity_report().items(),key=lambda item:(-item[1]['complexity'],item[0]))[:limit]
    def layer_totals(self):
        totals=defaultdict(int)
        for report in self.reports.values():
            for layer,data in report.layers.items(): totals[layer]+=data['shapes']
        return dict(totals)
    def validate_names(self):
        names=[c.name for c in self.layout.each_cell()]; return len(names)==len(set(names))
    def instance_counts(self): return {cell.name:sum(1 for _ in cell.each_inst()) for cell in self.layout.each_cell()}
    def local_shape_counts(self): return {cell.name:sum(cell.shapes(layer).size() for layer in self.layout.layer_indices()) for cell in self.layout.each_cell()}
    def root_cells(self):
        referenced={self.layout.cell(i.cell_index).name for cell in self.layout.each_cell() for i in cell.each_inst()}; return sorted(cell.name for cell in self.layout.each_cell() if cell.name not in referenced)
    def leaf_cells(self): return sorted(cell.name for cell in self.layout.each_cell() if not any(True for _ in cell.each_inst()))
    def max_depth(self,root=None): return max((len(path) for path in self.paths(self.layout,root)),default=0)
    def total_area(self): return sum(report.local_area for report in self.reports.values())
    def report_dict(self): return {name:asdict(report) for name,report in self.reports.items()}
    def analyze_layers(self):
        result={}
        for cell in self.layout.each_cell():
            result[cell.name]=self.scan_layers(cell)
        return result
    def depth_map(self):
        result={}
        for cell in self.layout.each_cell():
            result[cell.name]=max((len(path) for path in self.paths(self.layout,cell.name)),default=0)-1
        return result
    def instance_edges(self):
        edges=[]
        for cell in self.layout.each_cell():
            for instance in cell.each_inst():
                edges.append((cell.name,self.layout.cell(instance.cell_index).name,str(instance.trans)))
        return tuple(edges)
    def complexity_total(self): return sum(report.complexity for report in self.reports.values())
    def analysis_valid(self): return self.validate_names() and all(value.depth>=0 for value in self.reports.values())
    def dependency_count(self): return len(self.instance_edges())
    def cell_names(self): return tuple(sorted(self.reports))
    def has_cell(self,name): return name in self.reports
