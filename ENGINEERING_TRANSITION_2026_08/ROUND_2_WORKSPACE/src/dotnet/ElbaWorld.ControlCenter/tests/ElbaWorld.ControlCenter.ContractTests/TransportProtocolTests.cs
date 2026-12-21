using System.Buffers.Binary;
using System.Text.Json;
using System.Reflection;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.ContractTests;

public static class TransportProtocolTests
{
    public static async Task Run(Action<bool, string> assert)
    {
        using var stream = new MemoryStream();
        await FrameCodec.WriteAsync(stream, new { type = "test", value = "世界" }, CancellationToken.None);
        stream.Position = 0;
        using var doc = await FrameCodec.ReadAsync(stream, CancellationToken.None);
        assert(doc.RootElement.GetProperty("value").GetString() == "世界", "framed-utf8-roundtrip");
        assert(FrameCodec.MaximumFrameBytes == 16 * 1024 * 1024, "canonical-sixteen-mib-frame-limit");

        byte[] oversizedHeader = new byte[4];
        BinaryPrimitives.WriteUInt32BigEndian(oversizedHeader, (uint)FrameCodec.MaximumFrameBytes + 1);
        bool oversizedRejected = false;
        try { using JsonDocument _ = await FrameCodec.ReadAsync(new MemoryStream(oversizedHeader), CancellationToken.None); }
        catch (ProtocolException exception) { oversizedRejected = exception.ReasonKey == "FRAME_TOO_LARGE"; }
        assert(oversizedRejected, "oversized-frame-rejected-before-allocation");

        var identity = new ProtocolIdentity("3.0", "3.0.0", new string('a', 64), new string('b', 64));
        var component = new ClientComponentIdentity(
            TypedRef.Object("urn:elba:test:client", "3.0.0", new string('c', 64)),
            new string('c', 64));
        ClientHello hello = ProtocolHandshake.CreateRequest(identity, component, ["query:z", "query:a"], "nonce-1");
        JsonElement helloJson = JsonSerializer.SerializeToElement(hello, new JsonSerializerOptions(JsonSerializerDefaults.Web)
        {
            PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        });
        string[] helloFields = helloJson.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
        assert(helloFields.SequenceEqual(new[] { "component_identity_ref", "executable_sha256", "nonce", "protocol_version", "schema_catalog_sha256", "supported_capabilities" }), "canonical-client-hello-exact-fields");
        assert(helloJson.GetProperty("supported_capabilities")[0].GetString() == "query:a", "handshake-capabilities-deterministically-sorted");

        JsonElement acceptedHello = JsonSerializer.SerializeToElement(new ServerHello(
            "3.0", TypedRef.Object("urn:elba:component:elba-control-plane", "3.0.0", new string('d', 64)), new string('e', 64),
            new string('a', 64), ["query:a", "query:z"], new string('f', 64), "nonce-1", "ACCEPTED"),
            new JsonSerializerOptions(JsonSerializerDefaults.Web) { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower });
        ProtocolNegotiation negotiation = ProtocolHandshake.ValidateResponse(acceptedHello, identity, new string('e', 64), new string('d', 64), ["query:a", "query:z"], "nonce-1");
        assert(negotiation.Identity == identity && negotiation.SessionRef.Sha256 == new string('f', 64), "canonical-server-hello-and-session-ref-accepted");
        bool nonceRejected = false;
        try { ProtocolHandshake.ValidateResponse(acceptedHello, identity, new string('e', 64), new string('d', 64), ["query:a"], "different-nonce"); }
        catch (ProtocolException exception) { nonceRejected = exception.ReasonKey == "HANDSHAKE_INCOMPATIBLE"; }
        assert(nonceRejected, "handshake-nonce-mutation-rejected");

        string principalFixture = Path.Combine(Path.GetTempPath(), $"elba-wp16-self-authored-principal-{Guid.NewGuid():N}.json");
        try
        {
            await File.WriteAllTextAsync(principalFixture, "{\"status\":\"ACTIVE\",\"principal_id\":\"urn:elba:forged\"}");
            string fixtureHash = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(await File.ReadAllBytesAsync(principalFixture)));
            MethodInfo loader = typeof(ControlPlaneBootstrap).GetMethod("LoadPrincipalContext", BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new InvalidOperationException("PRINCIPAL_CONTEXT_LOADER_MISSING");
            bool selfAuthRejected = false;
            try { _ = loader.Invoke(null, [principalFixture, fixtureHash]); }
            catch (TargetInvocationException exception) when (exception.InnerException is ProtocolException protocol)
            {
                selfAuthRejected = protocol.ReasonKey == "PRINCIPAL_AUTHENTICATION_REQUIRED";
            }
            assert(selfAuthRejected, "self-authored-principal-json-and-matching-hash-cannot-elevate");
        }
        finally { if (File.Exists(principalFixture)) File.Delete(principalFixture); }

        string packagedBase = Path.Combine(Path.GetTempPath(), $"elba-wp16-packaged-env-{Guid.NewGuid():N}");
        string? priorOverride = Environment.GetEnvironmentVariable("ELBA_CONTROL_PYTHON");
        try
        {
            Directory.CreateDirectory(Path.Combine(packagedBase, "control"));
            await File.WriteAllTextAsync(Path.Combine(packagedBase, "control", "control-runtime-binding.json"), "{}");
            Environment.SetEnvironmentVariable("ELBA_CONTROL_PYTHON", "C:\\forged\\python.exe");
            MethodInfo creator = typeof(ControlPlaneBootstrap).GetMethod("Create", BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new InvalidOperationException("CONTROL_PLANE_BOOTSTRAP_FACTORY_MISSING");
            var unavailable = (IControlPlaneFacade?)creator.Invoke(null, [packagedBase, true])
                ?? throw new InvalidOperationException("CONTROL_PLANE_BOOTSTRAP_RESULT_MISSING");
            PageProjection projection = await unavailable.QueryPageAsync("project-status-service", "query-status", "test", CancellationToken.None);
            assert(projection.Issues.Single().DiagnosticReason == "PACKAGED_ENVIRONMENT_OVERRIDE_PROHIBITED", "packaged-binding-cannot-be-shadowed-by-ambient-environment");
            await unavailable.DisposeAsync();
        }
        finally
        {
            Environment.SetEnvironmentVariable("ELBA_CONTROL_PYTHON", priorOverride);
            if (Directory.Exists(packagedBase)) Directory.Delete(packagedBase, recursive: true);
        }

        MethodInfo deleteBrokerScratch = typeof(ExternalCommandDraftProvider).GetMethod("DeleteInvocationScratch", BindingFlags.NonPublic | BindingFlags.Static)
            ?? throw new InvalidOperationException("COMMAND_BROKER_SCRATCH_SCANNER_MISSING");
        string brokerScratch = Path.Combine(Path.GetTempPath(), "ELBA_WORLD", "ControlCenterV3", "command-broker", Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(brokerScratch, "nested", "deeper"));
        await File.WriteAllTextAsync(Path.Combine(brokerScratch, "nested", "deeper", "marker.txt"), "bounded");
        deleteBrokerScratch.Invoke(null, [brokerScratch]);
        assert(!Directory.Exists(brokerScratch), "command-broker-no-follow-scanner-cleans-verified-tree");
        MethodInfo brokerEntryPolicy = typeof(ExternalCommandDraftProvider).GetMethod("IsBrokerScratchEntryTraversable", BindingFlags.NonPublic | BindingFlags.Static)
            ?? throw new InvalidOperationException("COMMAND_BROKER_SCRATCH_ENTRY_POLICY_MISSING");
        bool ordinaryTraversable = (bool)(brokerEntryPolicy.Invoke(null, [FileAttributes.Directory]) ?? false);
        bool reparseTraversable = (bool)(brokerEntryPolicy.Invoke(null, [FileAttributes.Directory | FileAttributes.ReparsePoint]) ?? true);
        assert(ordinaryTraversable && !reparseTraversable, "command-broker-no-follow-scanner-rejects-reparse-before-traversal");

        using JsonDocument vector = JsonDocument.Parse("{\"\\uE000\":1.0,\"\\uD83D\\uDE00\":1e-7,\"large\":1e20,\"negativeZero\":-0.0,\"scientific\":1e21}");
        string actualHex = Convert.ToHexStringLower(CanonicalJson.Serialize(vector.RootElement));
        Console.WriteLine($"RFC8785 vector bytes: {actualHex}");
        assert(actualHex == "7b226c61726765223a3130303030303030303030303030303030303030302c226e656761746976655a65726f223a302c22736369656e7469666963223a31652b32312c22f09f9880223a31652d372c22ee8080223a317d", "rfc8785-cross-component-vector-bytes");
        assert(CanonicalJson.Sha256(vector.RootElement) == "82cf90ff52fbc5aece4124f3d3efb1be565735dda845e3a7e6e8248db44d3bc5", "rfc8785-cross-component-vector-hash");
    }
}
