from __future__ import annotations

from elba_world_runtime.qualification import QualificationRecord,QualificationResolver
from .helpers import ref


def record():
    return QualificationRecord("q","Simulation","1",ref("subject"),(ref("dependency"),),ref("environment"),frozenset({"runtime"}),frozenset({"execute"}),(),(),"QUALIFIED","2026-01-01T00:00:00Z","2026-01-01T00:00:00Z",None,ref("issuer"),ref("authority"))


def test_qualification_exact_dependency_binding_and_nontransitivity():
    resolver=QualificationResolver();qualified=resolver.evaluate((record(),),ref("subject"),"Simulation","execute","2026-08-25T00:00:00Z",observed_dependency_refs=(ref("dependency"),),observed_environment_ref=ref("environment"))
    assert qualified.status=="QUALIFIED"
    drift=resolver.evaluate((record(),),ref("subject"),"Simulation","execute","2026-08-25T00:00:00Z",observed_dependency_refs=(ref("changed","1"*64),))
    assert drift.status=="SUBJECT_DRIFT"
    successor=ref("successor")
    assert resolver.evaluate((record(),),successor,"Simulation","execute","2026-08-25T00:00:00Z").status=="NOT_QUALIFIED"
    assert not resolver.successor_inherits(record(),successor)
