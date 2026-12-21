using System.Diagnostics;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.IntegrationTests;

public static class CommandSignatureIntegrationTests
{
    private static readonly JsonSerializerOptions WireOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    };

    public static async Task Run(Action<bool, string> assert, string workspace, string python, string sourceRoot)
    {
        DateTimeOffset requested = DateTimeOffset.UtcNow;
        JsonElement parameters = JsonSerializer.SerializeToElement(new Dictionary<string, object?>(), WireOptions);
        TypedRef target = Ref("target");
        TypedRef principal = Ref("principal:operator");
        TypedRef permission = Ref("permission");
        var unsigned = new CommandEnvelope(
            "urn:elba:test:command:wp16",
            "world_execution.preflight",
            "urn:elba:test:idempotency:wp16",
            "CONTROL_COMMAND::world_execution.preflight",
            target,
            "ACTUAL",
            Ref("branch:actual"),
            Ref("realization:actual"),
            "wp16-signature-snapshot",
            0,
            principal,
            Ref("session"),
            permission,
            [Ref("authority")],
            [],
            [Ref("input")],
            parameters,
            CanonicalJson.Sha256(parameters),
            requested.ToString("O"),
            requested.AddMinutes(5).ToString("O"),
            "wp16-signature-nonce",
            true,
            null,
            null,
            "wp16-signature-correlation",
            new SignatureEnvelope("ED25519/JCS-SHA256/v1", "placeholder", principal.ObjectId!, "placeholder", requested.ToString("O"), Ref("trust")));

        string helper = Path.Combine(workspace, "tests", "python", "integration", "gui_command_signature_probe.py");
        var start = new ProcessStartInfo
        {
            FileName = python,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            WorkingDirectory = Path.GetTempPath(),
        };
        start.ArgumentList.Add(helper);
        string? systemRoot = Environment.GetEnvironmentVariable("SystemRoot");
        start.Environment.Clear();
        if (!string.IsNullOrWhiteSpace(systemRoot)) start.Environment["SystemRoot"] = systemRoot;
        start.Environment["PYTHONPATH"] = sourceRoot;
        start.Environment["PYTHONDONTWRITEBYTECODE"] = "1";
        start.Environment["PYTHONUTF8"] = "1";
        using Process process = Process.Start(start) ?? throw new InvalidOperationException("SIGNATURE_PROBE_START_FAILED");
        string input = JsonSerializer.Serialize(unsigned, WireOptions);
        await process.StandardInput.WriteAsync(input);
        process.StandardInput.Close();
        Task<string> stdout = process.StandardOutput.ReadToEndAsync();
        Task<string> stderr = process.StandardError.ReadToEndAsync();
        await process.WaitForExitAsync();
        string output = await stdout;
        string error = await stderr;
        if (process.ExitCode != 0) throw new InvalidOperationException($"SIGNATURE_PROBE_FAILED:{error}");

        using JsonDocument result = JsonDocument.Parse(output);
        assert(result.RootElement.GetProperty("profile").GetString() == "ED25519/JCS-SHA256/v1", "canonical-wp15-ed25519-profile-used");
        JsonElement checks = result.RootElement.GetProperty("mutation_checks");
        string[] materialFields = ["command_id", "requested_at", "nonce", "target_lane", "target_subject_ref.sha256", "parameters_sha256"];
        assert(materialFields.All(field => checks.GetProperty(field).GetString() == "REJECTED"), "all-material-command-mutations-rejected");

        JsonElement signedElement = result.RootElement.GetProperty("signed_envelope");
        CommandEnvelope signed = signedElement.Deserialize<CommandEnvelope>(WireOptions)
            ?? throw new InvalidOperationException("SIGNED_ENVELOPE_DESERIALIZATION_FAILED");
        JsonElement roundTrip = JsonSerializer.SerializeToElement(signed, WireOptions);
        assert(CanonicalJson.Sha256(signedElement) == CanonicalJson.Sha256(roundTrip), "csharp-roundtrip-preserves-exact-signed-envelope");

        var recording = new RecordingClient();
        var facade = new ControlPlaneFacade(recording);
        await facade.SubmitAsync(signed, CancellationToken.None);
        JsonElement submitted = JsonSerializer.SerializeToElement(recording.Captured!, WireOptions);
        assert(CanonicalJson.Sha256(signedElement) == CanonicalJson.Sha256(submitted), "facade-submits-provider-envelope-without-signature-material-mutation");
    }

    private static TypedRef Ref(string suffix) =>
        TypedRef.Object($"urn:elba:test:{suffix}", "1", new string('a', 64));

    private sealed class RecordingClient : IControlPlaneClient
    {
        public event EventHandler? ConnectionStateChanged { add { } remove { } }
        public CommandEnvelope? Captured { get; private set; }
        public bool IsConnected => true;
        public ProtocolIdentity? NegotiatedIdentity => null;
        public TypedRef? SessionRef => Ref("session");
        public Task HandshakeAsync(IReadOnlyCollection<string> requiredCapabilities, CancellationToken cancellationToken) => Task.CompletedTask;
        public Task<ControlResponseEnvelope> QueryAsync(string serviceId, string operationId, QueryRequest request, CancellationToken cancellationToken) => throw new NotSupportedException();
        public Task<ControlResponseEnvelope> CommandAsync(string commandType, CommandEnvelope envelope, CancellationToken cancellationToken)
        {
            Captured = envelope;
            JsonElement payload = JsonSerializer.SerializeToElement(new
            {
                command_id = envelope.CommandId,
                correlation_id = envelope.CorrelationId,
                status = "COMPLETED",
                outcome = "NO_OP",
                error_code = (string?)null,
                write_plan = (object?)null,
                write_plan_hash = (string?)null,
                validation_receipt_ref = Ref("validation"),
                authorization_decision_ref = Ref("authorization"),
                execution_ref = (TypedRef?)null,
                committed_revision_refs = Array.Empty<TypedRef>(),
                audit_receipt_ref = Ref("audit"),
                pre_state_ref = (TypedRef?)null,
                post_state_ref = (TypedRef?)null,
                changed_destinations = Array.Empty<string>(),
                started_at = envelope.RequestedAt,
                completed_at = envelope.RequestedAt,
                executor_ref = Ref("executor"),
            }, WireOptions);
            return Task.FromResult(new ControlResponseEnvelope(
                "request", envelope.CorrelationId, "OK", "3.0.0", envelope.ExpectedSnapshotId, [],
                JsonSerializer.SerializeToElement(new { }), "FRESH", payload, null));
        }
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;
    }
}
