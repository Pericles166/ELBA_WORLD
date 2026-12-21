using System.IO;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Contracts;

namespace ElbaWorld.ControlCenter.Services.Transport;

public sealed class ControlPlaneClient(
    Stream input,
    Stream output,
    ClientRouteCatalog routes,
    ProtocolIdentity expectedIdentity,
    ClientComponentIdentity clientIdentity,
    string expectedServerExecutableSha256,
    string expectedServerComponentSha256,
    TypedRef principalContextRef) : IControlPlaneClient
{
    private readonly SemaphoreSlim _gate = new(1, 1);
    private long _sequence;
    private bool _disposed;
    public event EventHandler? ConnectionStateChanged;
    public bool IsConnected { get; private set; }
    public ProtocolIdentity? NegotiatedIdentity { get; private set; }
    public TypedRef? SessionRef { get; private set; }

    public async Task HandshakeAsync(IReadOnlyCollection<string> requiredCapabilities, CancellationToken cancellationToken)
    {
        await _gate.WaitAsync(cancellationToken);
        try
        {
            string nonce = Guid.NewGuid().ToString("N");
            ClientHello hello = ProtocolHandshake.CreateRequest(expectedIdentity, clientIdentity, requiredCapabilities, nonce);
            await FrameCodec.WriteAsync(output, hello, cancellationToken);
            using JsonDocument response = await FrameCodec.ReadAsync(input, cancellationToken);
            ProtocolNegotiation negotiation = ProtocolHandshake.ValidateResponse(
                response.RootElement,
                expectedIdentity,
                expectedServerExecutableSha256,
                expectedServerComponentSha256,
                requiredCapabilities,
                nonce);
            NegotiatedIdentity = negotiation.Identity;
            SessionRef = negotiation.SessionRef;
            SetConnected(true);
        }
        catch
        {
            SetConnected(false);
            throw;
        }
        finally { _gate.Release(); }
    }

    public Task<ControlResponseEnvelope> QueryAsync(
        string serviceId,
        string operationId,
        QueryRequest request,
        CancellationToken cancellationToken)
    {
        var route = routes.Query(serviceId, operationId);
        return SendAsync(
            route.Method,
            route.Path,
            request,
            request.SnapshotToken,
            principalContextRef,
            Guid.NewGuid().ToString("N"),
            cancellationToken);
    }

    public Task<ControlResponseEnvelope> CommandAsync(
        string commandType,
        CommandEnvelope envelope,
        CancellationToken cancellationToken)
    {
        if (!string.Equals(commandType, envelope.CommandType, StringComparison.Ordinal))
            throw new ProtocolException("COMMAND_ROUTE_MISMATCH");
        var route = routes.Command(commandType);
        return SendAsync(
            route.Method,
            route.Path,
            envelope,
            envelope.ExpectedSnapshotId,
            envelope.PrincipalRef,
            envelope.CorrelationId,
            cancellationToken);
    }

    private async Task<ControlResponseEnvelope> SendAsync(
        string method,
        string path,
        object payload,
        string snapshotToken,
        TypedRef principal,
        string correlationId,
        CancellationToken cancellationToken)
    {
        if (!IsConnected) throw new ProtocolException("HANDSHAKE_REQUIRED");
        if (string.IsNullOrWhiteSpace(snapshotToken)) throw new ProtocolException("SNAPSHOT_REQUIRED");
        await _gate.WaitAsync(cancellationToken);
        bool writeStarted = false;
        bool responseCorrelated = false;
        try
        {
            string requestId = Interlocked.Increment(ref _sequence).ToString("D12");
            var request = new
            {
                request_id = requestId,
                correlation_id = correlationId,
                method = $"{method} {path}",
                contract_version = expectedIdentity.ContractVersion,
                snapshot_token = snapshotToken,
                principal_context_ref = principal,
                deadline = DateTimeOffset.UtcNow.AddSeconds(30).ToString("O"),
                payload,
            };
            writeStarted = true;
            await FrameCodec.WriteAsync(output, request, cancellationToken);
            using JsonDocument document = await FrameCodec.ReadAsync(input, cancellationToken);
            ControlResponseEnvelope? response;
            try
            {
                response = document.RootElement.Deserialize<ControlResponseEnvelope>(ProtocolJson.Options);
            }
            catch (JsonException exception)
            {
                throw new ProtocolException("RESPONSE_INVALID", exception);
            }
            if (response is null
                || response.RequestId != requestId
                || response.CorrelationId != correlationId
                || response.ContractVersion != expectedIdentity.ContractVersion)
                throw new ProtocolException("RESPONSE_CORRELATION_MISMATCH");
            responseCorrelated = true;
            if (response.Status != "OK")
                throw new ProtocolException(ResponseReason(response));
            if (response.Error is not null) throw new ProtocolException("RESPONSE_INVALID");
            return response;
        }
        catch
        {
            // Once a framed request may have entered the stream, any failure
            // before an exactly correlated response makes the session
            // unusable. Commands are never automatically replayed.
            if (writeStarted && !responseCorrelated) SetConnected(false);
            throw;
        }
        finally { _gate.Release(); }
    }

    private static string ResponseReason(ControlResponseEnvelope response)
    {
        if (response.Payload.ValueKind == JsonValueKind.Object
            && response.Payload.TryGetProperty("error_descriptor", out JsonElement descriptor)
            && descriptor.ValueKind == JsonValueKind.Object
            && descriptor.TryGetProperty("reason_key", out JsonElement reason))
            return reason.GetString() ?? response.Error ?? "CONTROL_PLANE_ERROR";
        return response.Error ?? "CONTROL_PLANE_ERROR";
    }

    internal void NotifyTransportClosed() => SetConnected(false);

    private void SetConnected(bool value)
    {
        if (IsConnected == value) return;
        IsConnected = value;
        ConnectionStateChanged?.Invoke(this, EventArgs.Empty);
    }

    public ValueTask DisposeAsync()
    {
        if (_disposed) return ValueTask.CompletedTask;
        _disposed = true;
        SetConnected(false);
        _gate.Dispose();
        input.Dispose();
        output.Dispose();
        return ValueTask.CompletedTask;
    }
}
