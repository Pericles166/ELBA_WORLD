using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IProposalQueryService : IQueryService { Task<ControlResponseEnvelope> QueryProposals(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetProposal(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetProposalHistory(QueryRequest r,CancellationToken c); }
