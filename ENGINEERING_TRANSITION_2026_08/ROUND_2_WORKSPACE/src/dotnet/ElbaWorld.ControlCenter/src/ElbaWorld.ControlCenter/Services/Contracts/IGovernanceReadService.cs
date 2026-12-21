using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IGovernanceReadService : IQueryService { Task<ControlResponseEnvelope> QueryAuthorities(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetCapabilityDecision(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> QueryAssignments(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> QueryDecisionLineage(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetUnassignedDocket(QueryRequest r,CancellationToken c); }
