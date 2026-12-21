using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IComponentIdentityService : IQueryService { Task<ControlResponseEnvelope> ListComponents(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetComponent(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> VerifyRuntimeIdentity(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetProtocolCompatibility(QueryRequest r,CancellationToken c); }
