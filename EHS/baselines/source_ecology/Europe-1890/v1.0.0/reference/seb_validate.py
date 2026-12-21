import json, sys
from pathlib import Path
FAMILIES=set(['OFFICIAL_ADMINISTRATIVE', 'DIPLOMATIC', 'MILITARY', 'FISCAL_STATISTICAL', 'LEGAL_JUDICIAL', 'PARLIAMENTARY_POLITICAL', 'PRESS_PUBLIC', 'PRIVATE_CORRESPONDENCE_DIARY', 'ASSOCIATIONAL_COMMERCIAL', 'RELIGIOUS_LOCAL', 'MATERIAL_SPATIAL', 'TESTIMONY_MEMORY', 'LATER_COMPILATION'])

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def result(passed, errors):
    print(json.dumps({"passed":passed,"errors":errors},ensure_ascii=False,indent=2))
    return 0 if passed else 2

def validate_trace(d):
    e=[]
    if d.get("schema")!="EHS-TRACE-EXPECTATION-1": e.append("schema")
    if d.get("evidence_status")!="NOT_EVIDENCE_UNTIL_ADMITTED": e.append("trace_is_not_evidence")
    if d.get("source_family") not in FAMILIES: e.append("source_family")
    for bad in ("document_text","invented_quote","fabricated_title","synthetic_primary_source_text"):
        if bad in d: e.append("synthetic_document_field_prohibited:"+bad)
    return e

def validate_evidence(d, horizon=None):
    e=[]
    if d.get("schema")!="EHS-EVIDENCE-OBJECT-1": e.append("schema")
    if d.get("source_family") not in FAMILIES: e.append("source_family")
    if d.get("model_only_input") is not False: e.append("model_only_prohibited")
    if d.get("synthetic_primary_source") is not False: e.append("synthetic_primary_source_prohibited")
    if d.get("source_origin") not in {"EXISTING_QUALIFIED_SOURCE","INSTITUTIONALLY_ENTAILED_RECORD","MATERIAL_OR_PUBLIC_TRACE","RETROSPECTIVE_RECONSTRUCTION"}:
        e.append("source_origin")
    routes=d.get("origin_route_ids",[])
    if not routes: e.append("origin_route_required")
    if horizon:
        ceiling=horizon.get("source_date_ceiling","")
        if d.get("production_date","") > ceiling: e.append("future_source_outside_horizon")
        od=d.get("opening_date")
        if od and od > horizon.get("historiographical_present",""): e.append("not_open_at_horizon")
    return e

def validate_corroboration(d):
    e=[]
    objs=d.get("evidence_objects",[])
    routes=[]
    for o in objs: routes.extend(o.get("origin_route_ids",[]))
    if d.get("claimed_independent_count",0) > len(set(routes)):
        e.append("false_independence_count")
    if d.get("status")=="CORROBORATED_MULTI_ROUTE" and len(set(routes))<2:
        e.append("multi_route_required")
    return e

def validate_silence(d):
    e=[]
    c=d.get("conditions",{})
    required=["route_could_know","system_covers_event_class","recording_expected","record_set_survives","horizon_accessible","search_adequate","salient_in_scope"]
    allowed=all(c.get(k) is True for k in required)
    if d.get("outcome")=="SILENCE_PRESUMPTIVE_ALLOWED" and not allowed:
        e.append("silence_conditions_insufficient")
    return e

def validate_baseline(d):
    e=[]
    if d.get("coverage",{}).get("source_families")!=13: e.append("source_family_count")
    if d.get("coverage",{}).get("actor_profiles")!=68: e.append("actor_profile_count")
    if d.get("coverage",{}).get("structural_country_profiles")!=64: e.append("structural_country_count")
    if d.get("coverage",{}).get("qualified_institution_trace_profiles")!=45: e.append("institution_count")
    if d.get("future_source_production",{}).get("synthetic_document_factory")!="PROHIBITED": e.append("synthetic_factory")
    if d.get("simulation_effect",{}).get("ticks_executed")!=0: e.append("simulation_ticks")
    return e

def main():
    kind=sys.argv[1]; p=sys.argv[2]; d=load(p)
    if kind=="trace": e=validate_trace(d)
    elif kind=="evidence":
        horizon=load(sys.argv[3]) if len(sys.argv)>3 else None
        e=validate_evidence(d,horizon)
    elif kind=="corroboration": e=validate_corroboration(d)
    elif kind=="silence": e=validate_silence(d)
    elif kind=="baseline": e=validate_baseline(d)
    else: e=["unknown_kind"]
    raise SystemExit(result(not e,e))
if __name__=="__main__": main()
