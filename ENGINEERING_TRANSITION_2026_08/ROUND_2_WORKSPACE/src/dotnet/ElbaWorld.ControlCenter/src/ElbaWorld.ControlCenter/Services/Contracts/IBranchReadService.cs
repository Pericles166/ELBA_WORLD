using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IBranchReadService : IQueryService { Task<ControlResponseEnvelope> ListBranches(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetBranch(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> CompareBranches(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetUncertainty(QueryRequest r,CancellationToken c); }
