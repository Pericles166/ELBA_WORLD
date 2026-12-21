using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;

namespace ElbaWorld.ControlCenter.Services.Transport;

public sealed record ProtocolNegotiation(ProtocolIdentity Identity, TypedRef SessionRef);

public static class ProtocolHandshake
{
    public static ClientHello CreateRequest(
        ProtocolIdentity expected,
        ClientComponentIdentity clientIdentity,
        IReadOnlyCollection<string> capabilities,
        string nonce) =>
        new(
            expected.ProtocolVersion,
            clientIdentity.ComponentIdentityRef,
            clientIdentity.ExecutableSha256,
            expected.SchemaCatalogSha256,
            capabilities.Order(StringComparer.Ordinal).ToArray(),
            nonce);

    public static ProtocolNegotiation ValidateResponse(
        JsonElement root,
        ProtocolIdentity expected,
        string expectedServerExecutableSha256,
        string expectedServerComponentSha256,
        IReadOnlyCollection<string> requiredCapabilities,
        string nonce)
    {
        ServerHello? server;
        try
        {
            server = root.Deserialize<ServerHello>(ProtocolJson.Options);
        }
        catch (JsonException exception)
        {
            throw new ProtocolException("HANDSHAKE_INCOMPATIBLE", exception);
        }
        if (server is null
            || server.Status != "ACCEPTED"
            || server.ProtocolVersion != expected.ProtocolVersion
            || !string.Equals(server.SchemaCatalogSha256, expected.SchemaCatalogSha256, StringComparison.OrdinalIgnoreCase)
            || !string.Equals(server.ExecutableSha256, expectedServerExecutableSha256, StringComparison.OrdinalIgnoreCase)
            || server.Nonce != nonce
            || server.SessionId.Length != 64
            || server.ComponentIdentityRef.RefType != "object"
            || server.ComponentIdentityRef.ObjectId != "urn:elba:component:elba-control-plane"
            || server.ComponentIdentityRef.RevisionId != "3.0.0"
            || !string.Equals(server.ComponentIdentityRef.Sha256, expectedServerComponentSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("HANDSHAKE_INCOMPATIBLE");

        var accepted = server.AcceptedCapabilities.ToHashSet(StringComparer.Ordinal);
        if (requiredCapabilities.Any(capability => !accepted.Contains(capability)))
            throw new ProtocolException("HANDSHAKE_CAPABILITY_MISSING");
        return new ProtocolNegotiation(
            expected,
            TypedRef.Object($"urn:elba:control-session:{server.SessionId}", "1", server.SessionId));
    }
}
