using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IProjectStatusAggregator : IQueryService { Task<ControlResponseEnvelope> GetSnapshot(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> RefreshSnapshot(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetLaneEvidence(QueryRequest r,CancellationToken c); }
