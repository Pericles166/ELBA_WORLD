using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IQualificationReadService : IQueryService { Task<ControlResponseEnvelope> QueryQualifications(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetQualification(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetProfile(QueryRequest r,CancellationToken c); Task<ControlResponseEnvelope> GetSubjectDrift(QueryRequest r,CancellationToken c); }
