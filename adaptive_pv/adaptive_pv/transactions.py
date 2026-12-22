"""Transactional KLayout box editing with journaled rollback."""
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class EditRecord:
    operation: str; cell: str; layer: int; before: tuple = (); after: tuple = ()

class LayoutTransaction:
    def __init__(self, layout, layer):
        self.layout=layout; self.layer=layer; self.records=[]; self._active=False; self._committed=False
    def __enter__(self):
        if self._active: raise RuntimeError('transaction already active')
        self._active=True; return self
    def _cell(self,name):
        cell=self.layout.cell(name)
        if cell is None: raise ValueError('unknown cell: '+name)
        return cell
    def add_box(self,cell,bbox):
        self._require_active(); import klayout.db as db; self._cell(cell).shapes(self.layer).insert(db.Box(*bbox)); self.records.append(EditRecord('add',cell,self.layer,(),tuple(bbox))); return bbox
    def delete_box(self,cell,bbox):
        self._require_active(); import klayout.db as db; target=db.Box(*bbox); shapes=self._cell(cell).shapes(self.layer); removed=[]
        for shape in shapes.each():
            if shape.is_box() and shape.box==target: removed.append(shape)
        for shape in removed: shapes.erase(shape)
        if not removed: raise KeyError('box not found')
        self.records.append(EditRecord('delete',cell,self.layer,tuple(bbox),())); return bbox
    def move_box(self,cell,before,after):
        self._require_active(); self.delete_box(cell,before); self.add_box(cell,after); self.records[-2]=EditRecord('move',cell,self.layer,tuple(before),tuple(after)); self.records.pop(); return after
    def _require_active(self):
        if not self._active or self._committed: raise RuntimeError('transaction is not active')
    def changes(self):
        from .incremental import Change
        return [Change(tuple(r.before or r.after),r.cell) for r in self.records]
    def rollback(self):
        if not self._active or self._committed: return False
        for record in reversed(self.records):
            cell=self._cell(record.cell); import klayout.db as db
            if record.operation=='add':
                target=db.Box(*record.after); shapes=cell.shapes(self.layer)
                for shape in list(shapes.each()):
                    if shape.is_box() and shape.box==target: shapes.erase(shape); break
            elif record.operation=='delete': cell.shapes(self.layer).insert(db.Box(*record.before))
            elif record.operation=='move':
                target=db.Box(*record.after); shapes=cell.shapes(self.layer)
                for shape in list(shapes.each()):
                    if shape.is_box() and shape.box==target: shapes.erase(shape); break
                shapes.insert(db.Box(*record.before))
        self._active=False; return True
    def commit(self):
        self._require_active(); self._committed=True; self._active=False; return tuple(self.records)
    def __exit__(self,typ,value,tb):
        if typ is not None: self.rollback()
        elif self._active: self.commit()
        return False
    def has_changes(self): return bool(self.records)
    def size(self): return len(self.records)
    def changed_bbox(self):
        boxes=[r.before for r in self.records if r.before]+[r.after for r in self.records if r.after]
        if not boxes: return None
        return (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    def validate(self):
        self._require_active(); return all(r.cell and r.layer==self.layer for r in self.records)

class EditJournal:
    def __init__(self): self.entries=[]
    def append(self,records): self.entries.extend(records)
    def last(self): return self.entries[-1] if self.entries else None
    def clear(self): self.entries.clear()
    def affected_cells(self): return sorted({r.cell for r in self.entries})
    def affected_layers(self): return sorted({r.layer for r in self.entries})
    def serialize(self): return [r.__dict__.copy() for r in self.entries]
    def count(self,operation=None): return sum(1 for r in self.entries if operation is None or r.operation==operation)
    def bbox(self):
        boxes=[r.before for r in self.entries if r.before]+[r.after for r in self.entries if r.after]
        return None if not boxes else (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    def replay(self,transaction):
        for record in self.entries:
            if record.operation=='add': transaction.add_box(record.cell,record.after)
            elif record.operation=='delete': transaction.delete_box(record.cell,record.before)
            elif record.operation=='move': transaction.move_box(record.cell,record.before,record.after)
        return transaction
    def operations(self): return tuple(record.operation for record in self.entries)
    def cells(self): return tuple(sorted({record.cell for record in self.entries}))
    def layers(self): return tuple(sorted({record.layer for record in self.entries}))
    def empty(self): return not self.entries
    def copy(self):
        result=EditJournal(); result.entries=list(self.entries); return result
