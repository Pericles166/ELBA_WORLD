from __future__ import annotations

from elba_world_runtime.coverage import CoverageEdge,CoverageManifest,CoverageNode,FlowContract,KnownOmission,RepresentationClass


def manifest(domain="trade"):
    nodes=(CoverageNode("europe",RepresentationClass.INTERNAL,"p"),CoverageNode("asia",RepresentationClass.AGGREGATE,"p"))
    edge=CoverageEdge("edge","europe","asia",RepresentationClass.ADAPTER,"reciprocal","BIDIRECTIONAL")
    flow=FlowContract("edge","europe","asia","BIDIRECTIONAL","tonne","monthly","reciprocal","u","residual","materiality")
    omission=KnownOmission("aggregate detail","possible feedback","explicit aggregate","u")
    metrics={"unresolved_material_flow":0,"unrepresented_actor_initiation":1,"unclosed_feedback":1,"unknown_reciprocity":0,"residual_magnitude":0,"evidence_limitation":1}
    return CoverageManifest(domain,nodes,(edge,),(flow,),(omission,),("residual",),metrics)


def test_global_boundary_no_silent_zero():
    value=manifest().value_or_unknown("missing",{})
    assert value=="OMITTED_UNRESOLVED" and value!=0
    assert manifest().value_or_unknown("edge",{})=="NOT_OBSERVED"
