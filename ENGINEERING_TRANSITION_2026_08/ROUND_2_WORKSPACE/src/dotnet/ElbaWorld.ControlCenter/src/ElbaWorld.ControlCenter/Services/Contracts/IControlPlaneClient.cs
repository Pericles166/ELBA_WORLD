using ElbaWorld.ControlCenter.Models.Generated;

namespace ElbaWorld.ControlCenter.Services.Contracts;

public interface IControlPlaneClient : IAsyncDisposable
{
    event EventHandler? ConnectionStateChanged;
    bool IsConnected { get; }
    ProtocolIdentity? NegotiatedIdentity { get; }
    TypedRef? SessionRef { get; }
    Task HandshakeAsync(IReadOnlyCollection<string> requiredCapabilities, CancellationToken cancellationToken);
    Task<ControlResponseEnvelope> QueryAsync(string serviceId, string operationId, QueryRequest request, CancellationToken cancellationToken);
    Task<ControlResponseEnvelope> CommandAsync(string commandType, CommandEnvelope envelope, CancellationToken cancellationToken);
}
