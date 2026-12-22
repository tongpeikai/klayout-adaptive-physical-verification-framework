class Verifier:
    def __init__(self, min_spacing=None, min_width=None, overlap=False, min_area=None):
        self.min_spacing=min_spacing; self.min_width=min_width; self.overlap=overlap; self.min_area=min_area
    def verify(self, layout, layer):
        try:
            import klayout.db as db
        except ImportError: raise RuntimeError('real klayout.db is required for geometry verification')
        top=layout.top_cell()
        if top is None: return []
        region=db.Region(top.begin_shapes_rec(layer))
        return self.verify_region_object(region, layer, region)

    def verify_region_object(self, region, layer, raw=None):
        import klayout.db as db
        if raw is None: raw=region
        from .violations import Violation
        violations=[]
        if self.min_spacing is not None:
            bad=region.space_check(self.min_spacing)
            for e in bad.each(): violations.append(Violation('min_spacing',layer,e.bbox().center().x,e.bbox().center().y,geometry=(e.bbox().left,e.bbox().bottom,e.bbox().right,e.bbox().top)))
        if self.min_width is not None:
            bad=region.width_check(self.min_width)
            for e in bad.each(): violations.append(Violation('min_width',layer,e.bbox().center().x,e.bbox().center().y,geometry=(e.bbox().left,e.bbox().bottom,e.bbox().right,e.bbox().top)))
        if self.overlap:
            # KLayout's overlap checker is pairwise; compare the original
            # shapes against the merged region and retain native EdgePairs.
            polygons=list(raw.each())
            for i,left in enumerate(polygons):
                for right in polygons[i+1:]:
                    pairs=db.Region(left).overlapping(db.Region(right))
                    for p in pairs.each():
                        violations.append(Violation('overlap',layer,p.bbox().center().x,p.bbox().center().y,geometry=(p.bbox().left,p.bbox().bottom,p.bbox().right,p.bbox().top)))
        if self.min_area is not None:
            for polygon in region.each():
                if polygon.area() < self.min_area:
                    b=polygon.bbox(); violations.append(Violation('min_area',layer,b.center().x,b.center().y,geometry=(b.left,b.bottom,b.right,b.top)))
        return violations

    def geometry_region(self, layout, layer, bbox=None):
        import klayout.db as db
        region=db.Region(layout.top_cell().begin_shapes_rec(layer))
        return region if bbox is None else region & db.Region(db.Box(*bbox))

    def verify_region(self, layout, layer, bbox):
        """Run the same native rules on a DBU bounding box."""
        try:
            import klayout.db as db
        except ImportError:
            raise RuntimeError('real klayout.db is required for geometry verification')
        sub=db.Layout(); cell=sub.create_cell('REGION'); li=sub.layer(1,0)
        region=self.geometry_region(layout,layer,bbox)
        cell.shapes(li).insert(region)
        return self.verify(sub,li)
