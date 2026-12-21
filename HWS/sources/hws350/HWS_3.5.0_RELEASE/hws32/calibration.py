from __future__ import annotations
import numpy as np


def abc_rejection(prior_sampler, simulator, observed_summary, distance_fn, draws:int, keep:int, seed:int=0):
    """Generic Approximate Bayesian Computation rejection calibration."""
    rng=np.random.default_rng(seed); records=[]
    for _ in range(int(draws)):
        theta=prior_sampler(rng)
        sim=simulator(theta,rng)
        dist=float(distance_fn(sim,observed_summary))
        records.append((dist,theta,sim))
    records.sort(key=lambda x:x[0])
    return records[:int(keep)]


def bootstrap_particle_filter(initial_particles, transition_fn, observation_loglik, observations, seed:int=0):
    """Bootstrap particle filter for partially observed nonlinear state models."""
    rng=np.random.default_rng(seed)
    particles=np.asarray(initial_particles,dtype=float).copy()
    n=len(particles); history=[]; log_evidence=0.0
    for t,obs in enumerate(observations):
        particles=transition_fn(particles,rng,t)
        logw=np.asarray(observation_loglik(particles,obs,t),dtype=float)
        m=float(np.max(logw)); w=np.exp(logw-m); sw=float(np.sum(w))
        if not np.isfinite(sw) or sw<=0: raise RuntimeError("particle weights collapsed")
        w/=sw; log_evidence += m + np.log(sw/n)
        idx=rng.choice(n,size=n,replace=True,p=w)
        particles=particles[idx]
        history.append(particles.copy())
    return {"particles":particles,"history":history,"log_evidence":float(log_evidence)}
