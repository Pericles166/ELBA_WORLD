from __future__ import annotations
import numpy as np

PROCESS_KEYS=(
    'security_war','peace_reconstruction','economic_accumulation','financial_stress',
    'demographic_transition','urban_industrial_transition','technology_diffusion',
    'mass_politics','public_health','international_order','energy_environment'
)

def process_vector(state:dict):
    countries=state.get('structural',{}).get('countries',{})
    if not countries: return {k:0.0 for k in PROCESS_KEYS}
    vals={k:[] for k in PROCESS_KEYS}
    for c in countries.values():
        eco=c.get('economy',{}); p=c.get('politics',{}); soc=c.get('social',{}); d=c.get('demography',{}); t=c.get('technology',{}); h=c.get('health',{}); mil=c.get('military',{}); peace=c.get('peace',{}); fin=c.get('finance',{}); en=c.get('energy',{}); env=c.get('environment',{})
        vals['security_war'].append(.7*float(mil.get('conflict_intensity',0))+.3*float(mil.get('mobilization',0)))
        vals['peace_reconstruction'].append(.55*float(peace.get('implementation_gap',0))+.45*float(peace.get('reconstruction_impulse',0)))
        g=float(eco.get('real_growth_annualized',0)); vals['economic_accumulation'].append(max(0,min(1,.5+3*g)))
        vals['financial_stress'].append(float(fin.get('stress',0)))
        old=float(d.get('age_cohorts',{}).get('65+',0)); pop=max(1,float(d.get('population',1))); vals['demographic_transition'].append(min(1,3*old/pop + 2*max(0,.03-float(d.get('birth_rate',.03)))))
        vals['urban_industrial_transition'].append(.5*float(soc.get('urbanization',0))+.5*float(eco.get('sector_shares',{}).get('industry',0)))
        adopt=t.get('adoption',{}); vals['technology_diffusion'].append(float(np.mean(list(adopt.values()))) if adopt else min(1,float(t.get('knowledge_stock',1))/3))
        vals['mass_politics'].append(.35*float(p.get('mass_grievance',0))+.30*float(p.get('mass_mobilization',0))+.20*float(p.get('elite_competition',0))+.15*(1-float(p.get('legitimacy',.65))))
        vals['public_health'].append(float(h.get('system_stress',0)))
        vals['international_order'].append(float(c.get('diplomacy',{}).get('threat_mean',.25)))
        vals['energy_environment'].append(.6*float(en.get('price_pressure',0))+.4*min(1,abs(float(env.get('weather_anomaly',0)))*3))
    return {k:float(np.clip(np.mean(v),0,1)) for k,v in vals.items()}

class PeriodizationEngine:
    """Post-hoc computational periodization; never scripts the future in advance."""
    def analyze(self,snapshots:list[tuple[str,dict]],boundary_threshold:float=.24,top_n:int=4):
        if not snapshots:return {'periods':[],'boundaries':[]}
        dates=[d for d,_ in snapshots]; mat=np.array([[process_vector(s)[k] for k in PROCESS_KEYS] for _,s in snapshots])
        boundaries=[]
        for i in range(1,len(mat)):
            # normalized structural change between adjacent observation windows
            dist=float(np.linalg.norm(mat[i]-mat[i-1])/np.sqrt(len(PROCESS_KEYS)))
            if dist>=boundary_threshold: boundaries.append({'index':i,'date':dates[i],'change_score':dist})
        cuts=[0]+[b['index'] for b in boundaries]+[len(mat)]
        periods=[]
        for a,b in zip(cuts[:-1],cuts[1:]):
            avg=mat[a:b].mean(axis=0); order=np.argsort(-avg)[:top_n]
            periods.append({'start':dates[a],'end':dates[b-1],'dominant_processes':[{'process':PROCESS_KEYS[i],'score':float(avg[i])} for i in order]})
        return {'periods':periods,'boundaries':boundaries,'process_keys':list(PROCESS_KEYS)}
