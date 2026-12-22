from adaptive_pv.audit import LocalAudit
def test_audit_memory_and_imports():
    audit=LocalAudit('.'); assert audit.check_resource(1024); assert not audit.check_resource(3*1024*1024); assert audit.failures()
