import argparse,json
from dataclasses import asdict, is_dataclass
def main(argv=None):
    p=argparse.ArgumentParser(); p.add_argument('layout'); p.add_argument('--layer',type=int,default=0); p.add_argument('--spacing',type=int); p.add_argument('--width',type=int); p.add_argument('--area',type=int); p.add_argument('--overlap',action='store_true'); p.add_argument('--config'); p.add_argument('--mode',choices=('full','partitioned','incremental'),default='full'); p.add_argument('--report'); a=p.parse_args(argv)
    if a.config:
        cfg=json.load(open(a.config)); a.spacing=cfg.get('min_spacing',a.spacing); a.width=cfg.get('min_width',a.width); a.area=cfg.get('min_area',a.area); a.overlap=cfg.get('overlap',a.overlap)
    try: import klayout.db as db
    except ImportError: p.error('klayout.db is required; install/build the official KLayout Python package')
    l=db.Layout(); l.read(a.layout)
    from .analyzer import HierarchicalAnalyzer
    result={'cells':HierarchicalAnalyzer().analyze(l),'mode':a.mode}
    if a.spacing is not None or a.width is not None or a.area is not None or a.overlap:
        from .engine import VerificationEngine
        from .verify import Verifier
        engine=VerificationEngine(Verifier(a.spacing,a.width,a.overlap,a.area),a.layer,halo=max(a.spacing or 0,a.width or 0))
        engine.prepare(l)
        if a.mode=='full': values=engine.full(l)
        elif a.mode=='partitioned': values=engine.partitioned(l)
        else:
            b=l.top_cell().bbox(); from .incremental import Change
            engine.full(l); values=engine.incremental(l,[Change((b.left,b.bottom,b.right,b.top),l.top_cell().name)])
        result['violations']=[asdict(v) if is_dataclass(v) else v for v in values]
        result['metrics']=engine.report()
    if a.report: open(a.report,'w').write(json.dumps(result,indent=2))
    else: print(json.dumps(result,indent=2))

if __name__ == '__main__':
    main()
