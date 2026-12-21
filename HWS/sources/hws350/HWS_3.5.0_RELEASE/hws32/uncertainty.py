from __future__ import annotations
import copy, json
from pathlib import Path
import numpy as np
from .types import ParameterSpec


def sample_parameter_specs(specs: dict[str,dict], seed:int=0) -> dict[str,float|str|int|bool]:
    """Sample epistemic parameters once per realization.

    This is intentionally separate from within-run aleatory RNG. A historical
    reconstruction can therefore be rerun with the same epistemic draw while
    changing event noise, or vice versa.
    """
    rng=np.random.default_rng(int(seed)); out={}
    for name,raw in specs.items():
        raw=dict(raw)
        if 'args' not in raw:
            d=raw.get('distribution','fixed').lower(); args={}
            if d=='fixed': args={'value':raw.get('value',raw.get('mean',0.0))}
            elif d=='uniform': args={'low':raw['low'],'high':raw['high']}
            elif d=='normal': args={'mean':raw.get('mean',0.0),'sd':raw.get('sd',raw.get('sigma',1.0)),'min':raw.get('low'),'max':raw.get('high')}
            elif d=='lognormal':
                # Shorthand mean/sigma are interpreted in level space approximately; explicit mean_log/sd_log is preferred.
                import math
                m=float(raw.get('mean',1.0)); cv=float(raw.get('sigma',.2))/max(1e-12,m)
                sdlog=math.sqrt(math.log(1+cv*cv)); meanlog=math.log(max(1e-12,m))-.5*sdlog*sdlog
                args={'mean_log':raw.get('mean_log',meanlog),'sd_log':raw.get('sd_log',sdlog)}
            elif d=='triangular': args={'left':raw['left'],'mode':raw['mode'],'right':raw['right']}
            elif d=='beta': args={k:raw[k] for k in ('alpha','beta')}; args.update({'low':raw.get('low',0),'high':raw.get('high',1)})
            elif d=='discrete': args={'values':raw['values'],'probabilities':raw.get('probabilities')}
            raw['args']=args
        if 'evidence' in raw: raw['evidence_grade']=raw.pop('evidence')
        if 'uncertainty' in raw: raw['uncertainty_kind']=raw.pop('uncertainty')
        allowed={'distribution','args','evidence_grade','uncertainty_kind','source','notes'}
        spec=ParameterSpec(name=name, **{k:v for k,v in raw.items() if k in allowed})
        out[name]=spec.sample(rng)
    return out


def sample_model_forms(registry: dict[str,dict], seed:int=0) -> dict[str,str]:
    rng=np.random.default_rng(int(seed)); out={}
    for domain,raw in registry.items():
        forms=raw.get('forms',[])
        if not forms: continue
        names=[f['id'] if isinstance(f,dict) else str(f) for f in forms]
        weights=np.asarray(raw.get('weights',[1]*len(names)),dtype=float)
        weights=weights/weights.sum()
        out[domain]=str(rng.choice(names,p=weights))
    return out


def apply_epistemic_draw(state:dict, parameter_draw:dict|None=None, model_forms:dict|None=None, draw_id:str|None=None):
    s=copy.deepcopy(state); e=s.setdefault('epistemic',{})
    e['parameter_draw']=copy.deepcopy(parameter_draw or {})
    e['model_forms']=copy.deepcopy(model_forms or {})
    if draw_id is not None: e['draw_id']=str(draw_id)
    return s


def load_registry(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))
