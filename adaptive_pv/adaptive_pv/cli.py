import argparse,json
from dataclasses import asdict, is_dataclass
def main(argv=None):
    p=argparse.ArgumentParser(); p.add_argument('layout'); p.add_argument('--layer',type=int,default=0); p.add_argument('--spacing',type=int); p.add_argument('--width',type=int); p.add_argument('--overlap',action='store_true'); p.add_argument('--report'); a=p.parse_args(argv)
    try: import klayout.db as db
    except ImportError: p.error('klayout.db is required; install/build the official KLayout Python package')
    l=db.Layout(); l.read(a.layout)
    from .analyzer import HierarchicalAnalyzer
    result={'cells':HierarchicalAnalyzer().analyze(l)}
    if a.spacing is not None or a.width is not None or a.overlap:
        result['violations']=[asdict(v) if is_dataclass(v) else v for v in __import__('adaptive_pv').Verifier(a.spacing,a.width,a.overlap).verify(l,a.layer)]
    if a.report: open(a.report,'w').write(json.dumps(result,indent=2))
    else: print(json.dumps(result,indent=2))

if __name__ == '__main__':
    main()
