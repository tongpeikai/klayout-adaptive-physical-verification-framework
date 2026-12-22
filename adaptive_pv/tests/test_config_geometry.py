import klayout.db as db
from adaptive_pv.config import FrameworkConfig,ConfigResolver
from adaptive_pv.geometry import GeometryExtractor
def test_config_merge_validation_and_environment():
    config=FrameworkConfig.from_dict({'mode':'partitioned','rules':{'spacing':30}}); assert config.rule_halo()==30; assert ConfigResolver(config).load(env={'ADAPTIVE_PV_WORKERS':'3'}).workers==3; assert 'ADAPTIVE_PV_MODE' in config.environment()
def test_geometry_extractor_recursive_signatures():
    l=db.Layout(); c=l.create_cell('TOP'); li=l.layer(1,0); c.shapes(li).insert(db.Box(0,0,10,10)); extractor=GeometryExtractor(l); assert extractor.count()==1 and extractor.area()==100 and len(extractor.signatures())==1
