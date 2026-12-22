from dataclasses import dataclass, asdict

@dataclass
class CellStats:
    name: str; instances: int; shapes: int; area: float; bbox: tuple; complexity: float

class HierarchicalAnalyzer:
    def analyze(self, layout):
        out = {}
        for cell in layout.each_cell():
            box = cell.bbox()
            area = 0.0; shapes = 0
            for layer in layout.layer_indices():
                s = cell.shapes(layer)
                shapes += s.size()
                for sh in s.each():
                    if sh.is_box(): area += sh.box.area() * layout.dbu * layout.dbu
                    elif sh.is_polygon(): area += sh.polygon.area() * layout.dbu * layout.dbu
            inst = sum(1 for _ in cell.each_inst())
            out[cell.name] = asdict(CellStats(cell.name, inst, shapes, area,
                (box.left, box.bottom, box.right, box.top), shapes + inst * 2))
        return out
    def reverse_index(self,layout):
        result={}
        for cell in layout.each_cell():
            for instance in cell.each_inst():
                child=layout.cell(instance.cell_index); result.setdefault(child.name,[]).append(cell.name)
        return {name:sorted(set(parents)) for name,parents in result.items()}
    def paths(self,layout,root=None):
        root=root or layout.top_cell().name; result=[]
        def walk(cell,path):
            result.append(tuple(path+[cell.name]))
            for instance in cell.each_inst(): walk(layout.cell(instance.cell_index),path+[cell.name])
        walk(layout.cell(root),[]); return result
    def object_count(self,layout,recursive=True):
        total=0
        for cell in layout.each_cell():
            local=sum(cell.shapes(layer).size() for layer in layout.layer_indices()); total+=local
            if recursive: total+=sum(1 for _ in cell.each_inst())
        return total
    def density(self,cell,layout):
        bbox=cell.bbox(); area=max(1,bbox.area()); return sum(cell.shapes(layer).size() for layer in layout.layer_indices())/area
    def complexity_vector(self,cell,layout):
        return {'local_shapes':sum(cell.shapes(layer).size() for layer in layout.layer_indices()),'instances':sum(1 for _ in cell.each_inst()),'density':self.density(cell,layout),'bbox_area':cell.bbox().area()}
    def affected_cells(self,layout,changed):
        reverse=self.reverse_index(layout); result=set(changed); pending=list(changed)
        while pending:
            name=pending.pop()
            for parent in reverse.get(name,()):
                if parent not in result: result.add(parent); pending.append(parent)
        return sorted(result)
