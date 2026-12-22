from dataclasses import dataclass
@dataclass(frozen=True)
class Tile:
    index: int; x0: int; y0: int; x1: int; y1: int; halo: int
    @property
    def core(self): return (self.x0, self.y0, self.x1, self.y1)
    @property
    def expanded(self): return (self.x0-self.halo, self.y0-self.halo, self.x1+self.halo, self.y1+self.halo)

class AdaptivePartitioner:
    def __init__(self, max_tiles=64, target_objects=500, halo=0):
        self.max_tiles=max_tiles; self.target_objects=target_objects; self.halo=halo
    def partition(self, bbox, objects):
        x0,y0,x1,y1=bbox; n=max(1, min(self.max_tiles, (objects+self.target_objects-1)//self.target_objects))
        cols=max(1, int(n**0.5)); rows=(n+cols-1)//cols
        tiles=[]
        for r in range(rows):
            for c in range(cols):
                if len(tiles)>=n: break
                xa=x0+(x1-x0)*c//cols; xb=x0+(x1-x0)*(c+1)//cols
                ya=y0+(y1-y0)*r//rows; yb=y0+(y1-y0)*(r+1)//rows
                tiles.append(Tile(len(tiles),xa,ya,xb,yb,self.halo))
        return tiles
    def validate(self, bbox, tiles):
        x0,y0,x1,y1=bbox
        if not tiles: return False
        cores=sorted((t.x0,t.y0,t.x1,t.y1) for t in tiles)
        return cores[0][0]==x0 and cores[0][1]==y0 and max(t[2] for t in cores)==x1 and max(t[3] for t in cores)==y1 and all(t.x0<t.x1 and t.y0<t.y1 for t in tiles)
    def owner(self, x, y, tiles):
        matches=[t for t in tiles if t.x0 <= x < t.x1 and t.y0 <= y < t.y1]
        return min(matches,key=lambda t:t.index).index if matches else None
