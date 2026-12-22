"""Native KLayout geometry extraction and stable signatures."""
from dataclasses import dataclass
import hashlib

@dataclass(frozen=True)
class ShapeRecord:
    cell: str; layer: int; kind: str; bbox: tuple; area: int; path: tuple=()
    def key(self): return (self.cell,self.layer,self.kind,self.bbox,self.path)
    def digest(self): return hashlib.sha256(repr(self.key()).encode()).hexdigest()

class GeometryExtractor:
    def __init__(self,layout): self.layout=layout
    def local(self,cell,layer):
        records=[]
        for index,shape in enumerate(cell.shapes(layer).each()): records.append(self.record(cell.name,layer,shape,('local',index)))
        return tuple(records)
    def recursive(self,cell,layer):
        iterator=cell.begin_shapes_rec(layer); records=[]; index=0
        while not iterator.at_end():
            shape=iterator.shape(); bbox=shape.bbox(); kind='box' if shape.is_box() else 'polygon' if shape.is_polygon() else 'other'; area=shape.box.area() if shape.is_box() else shape.polygon.area() if shape.is_polygon() else 0
            records.append(ShapeRecord(cell.name,layer,kind,(bbox.left,bbox.bottom,bbox.right,bbox.top),area,('recursive',index,str(iterator.trans())))); index+=1; iterator.next()
        return tuple(records)
    def record(self,cell,layer,shape,path=()):
        bbox=shape.bbox(); kind='box' if shape.is_box() else 'polygon' if shape.is_polygon() else 'other'; area=shape.box.area() if shape.is_box() else shape.polygon.area() if shape.is_polygon() else 0
        return ShapeRecord(cell,layer,kind,(bbox.left,bbox.bottom,bbox.right,bbox.top),area,path)
    def all_layers(self,cell=None):
        cell=cell or self.layout.top_cell(); return {layer:self.recursive(cell,layer) for layer in self.layout.layer_indices()}
    def count(self,cell=None): return sum(len(records) for records in self.all_layers(cell).values())
    def area(self,cell=None): return sum(record.area for records in self.all_layers(cell).values() for record in records)
    def bounds(self,cell=None):
        records=[record for records in self.all_layers(cell).values() for record in records]
        if not records: return None
        return (min(r.bbox[0] for r in records),min(r.bbox[1] for r in records),max(r.bbox[2] for r in records),max(r.bbox[3] for r in records))
    def by_cell(self,layer):
        result={}
        for cell in self.layout.each_cell(): result[cell.name]=self.local(cell,layer)
        return result
    def signatures(self,cell=None): return tuple(sorted(record.digest() for records in self.all_layers(cell).values() for record in records))
    def layer_counts(self,cell=None): return {layer:len(records) for layer,records in self.all_layers(cell).items()}
    def layer_areas(self,cell=None): return {layer:sum(record.area for record in records) for layer,records in self.all_layers(cell).items()}
    def cell_records(self,cell,layer): return self.local(cell,layer)
    def recursive_count(self,cell,layer): return len(self.recursive(cell,layer))
    def recursive_area(self,cell,layer): return sum(record.area for record in self.recursive(cell,layer))
    def find(self,digest,cell=None): return [record for records in self.all_layers(cell).values() for record in records if record.digest()==digest]
    def changed_signatures(self,old,new): return {'added':set(new)-set(old),'removed':set(old)-set(new),'equal':old==new}
    def transform_paths(self,cell,layer): return [record.path for record in self.recursive(cell,layer)]
    def statistics(self,cell=None):
        records=[record for values in self.all_layers(cell).values() for record in values]; areas=[r.area for r in records]
        return {'objects':len(records),'area':sum(areas),'min_area':min(areas,default=0),'max_area':max(areas,default=0),'layers':len(self.all_layers(cell))}
    def valid(self,cell=None): return self.count(cell)>=0 and self.area(cell)>=0
    def version_signature(self,cell=None): return (self.count(cell),self.area(cell),self.signatures(cell))
    def object_keys(self,cell=None): return tuple(record.key() for records in self.all_layers(cell).values() for record in records)
    def duplicate_keys(self,cell=None):
        keys=self.object_keys(cell); return tuple(key for key in set(keys) if keys.count(key)>1)
    def layer_bounds(self,layer,cell=None):
        records=self.all_layers(cell).get(layer,())
        return None if not records else (min(r.bbox[0] for r in records),min(r.bbox[1] for r in records),max(r.bbox[2] for r in records),max(r.bbox[3] for r in records))
    def empty_layers(self,cell=None): return tuple(layer for layer,records in self.all_layers(cell).items() if not records)
    def nonempty_layers(self,cell=None): return tuple(layer for layer,records in self.all_layers(cell).items() if records)
    def layer_object_map(self,cell=None): return {layer:tuple(r.digest() for r in records) for layer,records in self.all_layers(cell).items()}
