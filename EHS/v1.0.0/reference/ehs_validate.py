#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import argparse,json,sys,re

FORBIDDEN_WRITER_KEYS={
 'raw_state','raw_events','raw_output','rng','seed','latent_preference','actor_perception_truth',
 'robustness_branch','robustness_branches','controller','fail_closed','sha256_inventory','all_canon_facts',
 'proposal_count_dump','hws_trace','checkpoint_payload'
}

def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))

def walk_keys(x):
    if isinstance(x,dict):
        for k,v in x.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(x,list):
        for v in x: yield from walk_keys(v)

def validate_research(d):
    errs=[]
    for k in ('id','question','historiographical_present','retrospective_horizon','evidence_horizon','why_it_matters'):
        if not d.get(k): errs.append('missing:'+k)
    if isinstance(d.get('maturity_score'),(int,float)): errs.append('numeric_maturity_score_prohibited')
    return errs

def validate_evidence(d):
    errs=[]
    if d.get('epistemic_class')=='MODEL_ONLY' and d.get('evidence_refs'):
        errs.append('MODEL_ONLY_cannot_be_documentary_evidence')
    p=d.get('precision',{})
    for k in ('ontic','evidential','narrative'):
        if k not in p: errs.append('missing_precision:'+k)
    return errs

def validate_synthesis(d):
    errs=[]
    if d.get('writer_firewall')!='ENFORCED': errs.append('writer_firewall_not_enforced')
    if d.get('red_team_decision') not in ('PASS_FOR_DESIGNATED_PRODUCT','PASS_WITH_EXPLICIT_LIMITS'):
        errs.append('red_team_not_passed')
    forbidden=sorted(FORBIDDEN_WRITER_KEYS.intersection(set(walk_keys(d))))
    if forbidden: errs.append('forbidden_writer_keys:'+','.join(forbidden))
    if isinstance(d.get('maturity_score'),(int,float)): errs.append('numeric_maturity_score_prohibited')
    return errs

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('kind',choices=['research','evidence','synthesis'])
    ap.add_argument('file')
    a=ap.parse_args(); d=load(a.file)
    fn={'research':validate_research,'evidence':validate_evidence,'synthesis':validate_synthesis}[a.kind]
    errs=fn(d)
    print(json.dumps({'passed':not errs,'errors':errs},ensure_ascii=False,indent=2))
    return 0 if not errs else 2
if __name__=='__main__': raise SystemExit(main())
