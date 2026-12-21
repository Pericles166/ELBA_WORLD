using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Presentation;

namespace ElbaWorld.ControlCenter.Services;

public interface IControlPlaneFacade : IAsyncDisposable
{
    event EventHandler? ConnectionStateChanged;
    Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken);
    async Task<FunctionalPageProjection> QueryAsync(QueryInvocation invocation, CancellationToken cancellationToken)
    {
        PageProjection state = await QueryPageAsync(
            invocation.ServiceId,
            invocation.OperationId,
            invocation.SnapshotToken,
            cancellationToken);
        return StructuredProjectionFactory.FromLegacy(state, invocation);
    }
    Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken);
    Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken);
    string ConnectionState { get; }
    bool HasCommandSigningContext { get; }
    TypedRef? SessionRef { get; }
}
