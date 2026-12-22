class Verifier:
    def __init__(self, min_spacing=None, min_width=None, overlap=False):
        self.min_spacing=min_spacing; self.min_width=min_width; self.overlap=overlap
    def verify(self, layout, layer):
        try:
            import klayout.db as db
        except ImportError: raise RuntimeError('real klayout.db is required for geometry verification')
        top=layout.top_cell()
        if top is None: return []
        region=db.Region(top.begin_shapes_rec(layer))
        from .violations import Violation
        violations=[]
        if self.min_spacing is not None:
            bad=region.space_check(self.min_spacing)
            for e in bad.each(): violations.append(Violation('min_spacing',layer,e.bbox().center().x,e.bbox().center().y))
        if self.min_width is not None:
            bad=region.width_check(self.min_width)
            for e in bad.each(): violations.append(Violation('min_width',layer,e.bbox().center().x,e.bbox().center().y))
        if self.overlap:
            # KLayout's overlap checker is pairwise; compare the original
            # shapes against the merged region and retain native EdgePairs.
            raw=db.Region(top.begin_shapes_rec(layer))
            for p in raw.overlapping(raw).each():
                violations.append(Violation('overlap',layer,p.bbox().center().x,p.bbox().center().y))
        return violations

    def verify_region(self, layout, layer, bbox):
        """Run the same native rules on a DBU bounding box."""
        try:
            import klayout.db as db
        except ImportError:
            raise RuntimeError('real klayout.db is required for geometry verification')
        clipped=db.Region(db.Box(*bbox)); sub=db.Layout(); cell=sub.create_cell('REGION'); li=sub.layer(1,0)
        top=layout.top_cell()
        if top is None: return []
        region=db.Region(top.begin_shapes_rec(layer))
        region &= clipped
        cell.shapes(li).insert(region)
        return self.verify(sub,li)
