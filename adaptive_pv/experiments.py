"""Deterministic multi-scale benchmark driver."""
import argparse, json, random, tempfile, os, subprocess, sys
import klayout.db as db

def make_layout(objects, path):
    random.seed(1100+objects); l=db.Layout(); top=l.create_cell('TOP'); li=l.layer(1,0)
    side=max(1,int(objects**0.5))
    for i in range(objects):
        x=(i%side)*20; y=(i//side)*20; w=5+random.randrange(8)
        top.shapes(li).insert(db.Box(x,y,x+w,y+w))
    l.write(path); return path
def main():
    p=argparse.ArgumentParser(); p.add_argument('--objects',default='100,1000,10000'); p.add_argument('--repeats',type=int,default=10); p.add_argument('--output',default='scale-results.json'); a=p.parse_args(); results=[]
    with tempfile.TemporaryDirectory() as td:
        for n in (int(x) for x in a.objects.split(',')):
            path=make_layout(n,os.path.join(td,str(n)+'.gds')); out=os.path.join(td,str(n)+'.json')
            subprocess.run([sys.executable,os.path.join(os.path.dirname(__file__),'benchmark.py'),'--layout',path,'--repeats',str(a.repeats),'--output',out],check=True)
            data=json.load(open(out)); data['objects']=n; results.append(data)
    json.dump(results,open(a.output,'w'),indent=2); print(json.dumps(results,indent=2))
if __name__=='__main__': main()
