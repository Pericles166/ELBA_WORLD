from __future__ import annotations
from collections import defaultdict
import heapq

class FederationPlan:
    """Explicit federate dependency graph; prevents accidental order dependence."""
    def __init__(self,federates):
        federates=list(federates)
        names=[f.name for f in federates]
        if len(names)!=len(set(names)): raise ValueError('duplicate federate name')
        self.federates={f.name:f for f in federates}
    def ordered(self):
        indeg={n:0 for n in self.federates}; adj=defaultdict(list)
        for n,f in self.federates.items():
            for dep in getattr(f,'requires',()):
                if dep not in self.federates: raise ValueError(f'{n} requires missing federate {dep}')
                adj[dep].append(n); indeg[n]+=1
        q=[n for n,d in indeg.items() if d==0]; heapq.heapify(q); out=[]
        while q:
            n=heapq.heappop(q); out.append(self.federates[n])
            for m in sorted(adj[n]):
                indeg[m]-=1
                if indeg[m]==0:heapq.heappush(q,m)
        if len(out)!=len(self.federates): raise ValueError('federate dependency cycle')
        return out
