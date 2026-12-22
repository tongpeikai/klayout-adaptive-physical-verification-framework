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
