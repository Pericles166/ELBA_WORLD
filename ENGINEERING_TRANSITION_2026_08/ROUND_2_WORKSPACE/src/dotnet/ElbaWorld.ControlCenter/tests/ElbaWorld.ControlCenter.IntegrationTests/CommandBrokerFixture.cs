using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.IntegrationTests;

public static class CommandBrokerFixture
{
    private static readonly JsonSerializerOptions WireOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    };

    public static async Task RunAsync()
    {
        using JsonDocument document = await FrameCodec.ReadAsync(Console.OpenStandardInput(), CancellationToken.None);
        var request = document.RootElement.Deserialize<ExternalCommandDraftProvider.BrokerRequest>(WireOptions)
            ?? throw new InvalidOperationException("BROKER_FIXTURE_REQUEST_INVALID");
        CommandPreparationRequest value = request.Request;
        string? writePlan = value.CommandType == "world_execution.preflight" ? null : new string('b', 64);
        var envelope = new CommandEnvelope(
            "urn:elba:test:broker:command",
            value.CommandType,
            "urn:elba:test:broker:idempotency",
            $"CONTROL_COMMAND::{value.CommandType}",
            value.TargetSubjectRef,
            value.TargetLane,
            value.BranchRef,
            value.RealizationRef,
            value.ExpectedSnapshotId,
            value.ExpectedRevision,
            value.PrincipalRef,
            value.SessionRef,
            value.PermissionSnapshotRef,
            value.PermissionProvenanceRefs,
            value.QualificationRefs,
            value.InputRefs,
            value.Parameters,
            value.ParametersSha256,
            DateTimeOffset.UtcNow.ToString("O"),
            DateTimeOffset.UtcNow.AddMinutes(5).ToString("O"),
            "broker-fixture-nonce",
            value.DryRun,
            writePlan,
            value.DryRun ? null : "broker-fixture-confirmation",
            "broker-fixture-correlation",
            new SignatureEnvelope("ED25519/JCS-SHA256/v1", "synthetic-broker-fixture", value.PrincipalRef.ObjectId!, "synthetic-test-signature", DateTimeOffset.UtcNow.ToString("O"), Ref("trust")));
        var prepared = new PreparedCommand(envelope, "TEST_ONLY_CONTENT_BOUND_AUTHORITY", value.TargetSubjectRef.ObjectId!, "TEST_ONLY_ROLLBACK_SEMANTICS");
        var response = new ExternalCommandDraftProvider.BrokerResponse(
            ExternalCommandDraftProvider.Protocol,
            request.RequestId,
            "OK",
            prepared,
            null);
        await FrameCodec.WriteAsync(Console.OpenStandardOutput(), response, CancellationToken.None);
    }

    private static TypedRef Ref(string suffix) =>
        TypedRef.Object($"urn:elba:test:broker:{suffix}", "1", new string('a', 64));
}
