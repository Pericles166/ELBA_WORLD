using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts;
public interface IQueryService { Task<ControlResponseEnvelope> InvokeAsync(string operation, QueryRequest request, CancellationToken cancellationToken); }
public interface ICommandGateway { Task<ControlResponseEnvelope> SubmitAsync(string commandType, CommandEnvelope envelope, CancellationToken cancellationToken); }
