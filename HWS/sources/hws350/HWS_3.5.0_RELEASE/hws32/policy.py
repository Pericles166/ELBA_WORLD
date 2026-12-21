from __future__ import annotations
import copy
from dataclasses import dataclass,asdict

@dataclass(frozen=True)
class PolicyLever:
    policy_id:str
    target_path:str
    value:float
    mode:str='set'  # set/add/multiply
    start_month:int=1
    end_month:int|None=None
    evidence_grade:str='D'


def _set_path(obj,path,value,mode):
    toks=path.split('.'); cur=obj
    for t in toks[:-1]: cur=cur.setdefault(t,{})
    k=toks[-1]; old=cur.get(k,0.0)
    if mode=='set': cur[k]=value
    elif mode=='add': cur[k]=old+value
    elif mode=='multiply': cur[k]=old*value
    else: raise ValueError(f'unknown policy mode {mode}')


def apply_policy_levers(state:dict,levers:list[PolicyLever],month_index:int):
    out=copy.deepcopy(state); applied=[]
    for p in levers:
        if month_index<p.start_month or (p.end_month is not None and month_index>p.end_month): continue
        _set_path(out['structural'],p.target_path,p.value,p.mode); applied.append(asdict(p))
    out.setdefault('runtime',{})['policies_applied']=applied
    return out
