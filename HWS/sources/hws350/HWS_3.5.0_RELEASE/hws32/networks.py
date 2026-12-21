from __future__ import annotations
import math

class NetworkLayer:
    """Typed sparse edge utilities for transport, trade, migration, diplomacy and information.

    Edges remain ordinary JSON records for archive transparency; this wrapper
    supplies reproducible diagnostics without imposing a single network theory.
    """
    def __init__(self, nodes, edges):
        self.nodes=list(nodes); self.edges=list(edges or [])
    def weighted_degree(self, weight='weight'):
        d={n:0.0 for n in self.nodes}
        for e in self.edges:
            a=e.get('a',e.get('from')); b=e.get('b',e.get('to')); w=float(e.get(weight,1.0))
            if a in d:d[a]+=w
            if b in d:d[b]+=w
        return d
    def shortest_path_cost(self, source, target, cost='distance'):
        # Dijkstra, no external graph dependency and deterministic tie handling.
        dist={n:math.inf for n in self.nodes}; dist[source]=0.0; unseen=set(self.nodes)
        adj={n:[] for n in self.nodes}
        for e in self.edges:
            a=e.get('a',e.get('from')); b=e.get('b',e.get('to')); c=max(0.0,float(e.get(cost,1.0)))
            if a in adj and b in adj:
                adj[a].append((b,c));
                if not e.get('directed',False): adj[b].append((a,c))
        while unseen:
            u=min(unseen,key=lambda n:(dist[n],str(n)))
            unseen.remove(u)
            if not math.isfinite(dist[u]) or u==target: break
            for v,c in adj[u]:
                if v in unseen and dist[u]+c<dist[v]: dist[v]=dist[u]+c
        return dist.get(target,math.inf)
