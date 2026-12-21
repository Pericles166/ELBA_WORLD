using System.Diagnostics;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.IntegrationTests;

public static class LifecycleIntegrationTests
{
    public static async Task Run(Action<bool, string> assert, ControlPlaneLaunchOptions options)
    {
        var diagnostics = new BoundedDiagnosticBuffer(ControlPlaneProcessHost.MaximumDiagnosticEntries);
        for (int index = 0; index < 100; index++) diagnostics.Add($"secret-token-{index}");
        assert(diagnostics.Entries.Count == ControlPlaneProcessHost.MaximumDiagnosticEntries, "stderr-diagnostic-buffer-is-strictly-bounded");
        assert(diagnostics.Entries.All(value => value.StartsWith("sha256:", StringComparison.Ordinal) && !value.Contains("secret-token", StringComparison.Ordinal)),
            "stderr-diagnostics-are-digest-only-and-redacted");

        var hosted = new HostedControlPlaneFacade(options);
        PageProjection first = await hosted.QueryPageAsync("project-status-aggregator", "GetSnapshot", "BOOTSTRAP", CancellationToken.None);
        int firstProcess = hosted.HostedProcessIdForDiagnostics ?? throw new InvalidOperationException("HOST_PROCESS_ID_MISSING");
        assert(hosted.ConnectionState == "CONNECTED", "hosted-facade-connects-before-crash-test");

        using (Process process = Process.GetProcessById(firstProcess))
        {
            process.Kill(entireProcessTree: true);
            await process.WaitForExitAsync();
        }
        await WaitUntilAsync(() => hosted.ConnectionState == "DEGRADED");
        assert(hosted.ConnectionState == "DEGRADED", "unexpected-control-process-exit-transitions-degraded");

        bool commandRejectedWithoutRestart = false;
        try { await hosted.SubmitAsync(DummyEnvelope(first.SnapshotId), CancellationToken.None); }
        catch (ProtocolException exception) { commandRejectedWithoutRestart = exception.ReasonKey == "CONTROL_PLANE_SESSION_REQUIRED"; }
        assert(commandRejectedWithoutRestart && hosted.HostedProcessIdForDiagnostics == firstProcess,
            "command-after-crash-fails-closed-without-automatic-restart-or-replay");

        PageProjection recovered = await hosted.QueryPageAsync("project-status-aggregator", "GetSnapshot", "BOOTSTRAP", CancellationToken.None);
        int secondProcess = hosted.HostedProcessIdForDiagnostics ?? throw new InvalidOperationException("RESTARTED_PROCESS_ID_MISSING");
        assert(recovered.LoadState == "READY" && secondProcess != firstProcess && hosted.ConnectionState == "CONNECTED",
            "later-explicit-query-performs-one-controlled-fresh-restart");

        await hosted.DisposeAsync();
        await WaitUntilAsync(() => !IsRunning(secondProcess));
        assert(!IsRunning(secondProcess), "facade-disposal-leaves-no-python-child-process");
    }

    private static CommandEnvelope DummyEnvelope(string snapshot)
    {
        TypedRef reference = TypedRef.Object("urn:elba:test:lifecycle", "1", new string('a', 64));
        JsonElement parameters = JsonSerializer.SerializeToElement(new { probe = true });
        return new(
            "lifecycle-command", "world_execution.preflight", "lifecycle-idempotency", "CONTROL_COMMAND::world_execution.preflight",
            reference, "ACTUAL", reference, reference, snapshot, 0, reference, reference, reference, [reference], [], [],
            parameters, CanonicalJson.Sha256(parameters), DateTimeOffset.UtcNow.ToString("O"), DateTimeOffset.UtcNow.AddMinutes(1).ToString("O"),
            "lifecycle-nonce", true, null, null, "lifecycle-correlation",
            new SignatureEnvelope("TEST", "test", "test", "test", DateTimeOffset.UtcNow.ToString("O"), reference));
    }

    private static async Task WaitUntilAsync(Func<bool> predicate)
    {
        for (int attempt = 0; attempt < 200 && !predicate(); attempt++) await Task.Delay(10);
    }

    private static bool IsRunning(int processId)
    {
        try { using Process process = Process.GetProcessById(processId); return !process.HasExited; }
        catch (ArgumentException) { return false; }
    }
}
