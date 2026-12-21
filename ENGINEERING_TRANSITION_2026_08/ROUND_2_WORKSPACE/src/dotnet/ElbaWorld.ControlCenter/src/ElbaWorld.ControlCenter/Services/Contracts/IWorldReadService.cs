using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IWorldReadService : IQueryService { Task<ControlResponseEnvelope> GetWorld(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> QueryRegions(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> QueryCoverage(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetResolutionHistory(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetResidualBoundary(QueryRequest r,CancellationToken c); }
