using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using ElbaWorld.ControlCenter.Services.Contracts;

namespace ElbaWorld.ControlCenter.Services.Transport;

/// <summary>
/// Explicit, hash-pinned one-shot broker boundary. The broker owns credentials
/// and returns the complete signed envelope; the GUI never receives a key and
/// never changes any signed material.
/// </summary>
public sealed class ExternalCommandDraftProvider : ICommandDraftProvider
{
    public const string Protocol = "ELBA_COMMAND_DRAFT_BROKER/1";
    private readonly string _executable;
    private readonly string _expectedSha256;
    private readonly BoundedDiagnosticBuffer _stderrDiagnostics = new(ControlPlaneProcessHost.MaximumDiagnosticEntries);
    public IReadOnlyList<string> DiagnosticStderrDigests => _stderrDiagnostics.Entries;

    public ExternalCommandDraftProvider(string executable, string expectedSha256)
    {
        _executable = Path.GetFullPath(executable);
        _expectedSha256 = expectedSha256.ToLowerInvariant();
        if (!Path.IsPathFullyQualified(_executable) || !File.Exists(_executable) || !IsSha256(_expectedSha256))
            throw new ProtocolException("COMMAND_BROKER_CONFIGURATION_INVALID");
        string actual = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(_executable)));
        if (actual != _expectedSha256) throw new ProtocolException("COMMAND_BROKER_EXECUTABLE_DRIFTED");
    }

    public bool IsAvailable => true;

    public async Task<PreparedCommand> PrepareAsync(CommandPreparationRequest request, CancellationToken cancellationToken)
    {
        await using FileStream executableStream = File.Open(
            _executable, FileMode.Open, FileAccess.Read, FileShare.Read);
        string actual = Convert.ToHexStringLower(await SHA256.HashDataAsync(executableStream, cancellationToken));
        if (!string.Equals(actual, _expectedSha256, StringComparison.Ordinal))
            throw new ProtocolException("COMMAND_BROKER_EXECUTABLE_DRIFTED");

        string brokerRoot = ControlPlaneProcessHost.ValidateScratchRoot(
            Path.Combine(Path.GetTempPath(), "ELBA_WORLD", "ControlCenterV3", "command-broker"));
        string scratch = ControlPlaneProcessHost.ValidateScratchRoot(
            Path.Combine(brokerRoot, Guid.NewGuid().ToString("N")));
        Directory.CreateDirectory(scratch);
        ControlPlaneProcessHost.ValidateScratchRoot(scratch);
        var start = new ProcessStartInfo
        {
            FileName = _executable,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            WorkingDirectory = scratch,
        };
        start.ArgumentList.Add("--elba-command-draft-broker");
        start.ArgumentList.Add(Protocol);
        string? systemRoot = Environment.GetEnvironmentVariable("SystemRoot");
        start.Environment.Clear();
        if (!string.IsNullOrWhiteSpace(systemRoot)) start.Environment["SystemRoot"] = systemRoot;
        start.Environment["TEMP"] = scratch;
        start.Environment["TMP"] = scratch;

        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeout.CancelAfter(TimeSpan.FromSeconds(15));
        string requestId = Guid.NewGuid().ToString("N");
        Process? process = null;
        Task standardError = Task.CompletedTask;
        Exception? primaryFailure = null;
        try
        {
            process = Process.Start(start) ?? throw new ProtocolException("COMMAND_BROKER_START_FAILED");
            standardError = DrainStandardErrorAsync(process.StandardError, timeout.Token);
            await FrameCodec.WriteAsync(process.StandardInput.BaseStream, new BrokerRequest(Protocol, requestId, request), timeout.Token);
            process.StandardInput.Close();
            using JsonDocument responseDocument = await FrameCodec.ReadAsync(process.StandardOutput.BaseStream, timeout.Token);
            string[] fields = responseDocument.RootElement.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
            if (!fields.SequenceEqual(new[] { "prepared_command", "protocol", "reason_key", "request_id", "status" }))
                throw new ProtocolException("COMMAND_BROKER_RESPONSE_INVALID");
            BrokerResponse? response = responseDocument.RootElement.Deserialize<BrokerResponse>(ProtocolJson.Options);
            if (response is null || response.Protocol != Protocol || response.RequestId != requestId)
                throw new ProtocolException("COMMAND_BROKER_RESPONSE_INVALID");
            if (response.Status != "OK" || response.PreparedCommand is null)
                throw new ProtocolException(response.ReasonKey ?? "COMMAND_BROKER_DENIED");
            await process.WaitForExitAsync(timeout.Token);
            if (process.ExitCode != 0 || process.StandardOutput.BaseStream.ReadByte() != -1)
                throw new ProtocolException("COMMAND_BROKER_RESPONSE_INVALID");
            return response.PreparedCommand;
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            primaryFailure = new ProtocolException("COMMAND_BROKER_TIMEOUT");
            throw primaryFailure;
        }
        catch (Exception exception)
        {
            primaryFailure = exception;
            throw;
        }
        finally
        {
            Exception? cleanupFailure = null;
            try
            {
                try { if (process is not null && !process.HasExited) process.Kill(entireProcessTree: true); }
                catch (Exception exception) when (exception is InvalidOperationException or System.ComponentModel.Win32Exception)
                {
                    cleanupFailure = exception;
                }
                try { await standardError; }
                catch (Exception exception) when (exception is OperationCanceledException or IOException or ObjectDisposedException)
                {
                    cleanupFailure ??= exception;
                }
                try { DeleteInvocationScratch(scratch); }
                catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or ProtocolException)
                {
                    cleanupFailure ??= exception;
                }
                process?.Dispose();
            }
            finally
            {
                if (primaryFailure is null && cleanupFailure is not null)
                    throw new ProtocolException("COMMAND_BROKER_CLEANUP_FAILED");
            }
        }
    }

    private async Task DrainStandardErrorAsync(StreamReader reader, CancellationToken cancellationToken)
    {
        while (true)
        {
            string? line = await reader.ReadLineAsync(cancellationToken);
            if (line is null) return;
            _stderrDiagnostics.Add(line);
        }
    }

    private static void DeleteInvocationScratch(string scratch)
    {
        string validated = ControlPlaneProcessHost.ValidateScratchRoot(scratch);
        if (!Directory.Exists(validated)) return;

        var pending = new Stack<string>();
        var directories = new List<string>();
        var files = new List<string>();
        pending.Push(validated);
        while (pending.Count > 0)
        {
            string directory = pending.Pop();
            ControlPlaneProcessHost.ValidateScratchRoot(directory);
            if (!IsBrokerScratchEntryTraversable(File.GetAttributes(directory)))
                throw new ProtocolException("COMMAND_BROKER_SCRATCH_REPARSE_POINT");
            directories.Add(directory);
            foreach (FileSystemInfo item in new DirectoryInfo(directory).EnumerateFileSystemInfos())
            {
                // Inspect metadata before deciding whether a child is traversable.
                // A broker-created link is never followed by cleanup.
                if (!IsBrokerScratchEntryTraversable(item.Attributes))
                    throw new ProtocolException("COMMAND_BROKER_SCRATCH_REPARSE_POINT");
                if (item is DirectoryInfo childDirectory) pending.Push(childDirectory.FullName);
                else files.Add(item.FullName);
            }
        }

        foreach (string file in files)
        {
            ValidateBrokerScratchMember(file, validated);
            if (!IsBrokerScratchEntryTraversable(File.GetAttributes(file)))
                throw new ProtocolException("COMMAND_BROKER_SCRATCH_REPARSE_POINT");
            File.Delete(file);
        }
        foreach (string directory in directories.OrderByDescending(item => item.Length))
        {
            ControlPlaneProcessHost.ValidateScratchRoot(directory);
            if (!IsBrokerScratchEntryTraversable(File.GetAttributes(directory)))
                throw new ProtocolException("COMMAND_BROKER_SCRATCH_REPARSE_POINT");
            Directory.Delete(directory, recursive: false);
        }
    }

    private static bool IsBrokerScratchEntryTraversable(FileAttributes attributes) =>
        (attributes & FileAttributes.ReparsePoint) == 0;

    private static void ValidateBrokerScratchMember(string path, string scratchRoot)
    {
        string resolved = Path.GetFullPath(path);
        string boundary = scratchRoot.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
            + Path.DirectorySeparatorChar;
        if (!resolved.StartsWith(boundary, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("COMMAND_BROKER_SCRATCH_BOUNDARY_INVALID");
        string? parent = Path.GetDirectoryName(resolved);
        while (parent is not null && parent.StartsWith(boundary, StringComparison.OrdinalIgnoreCase))
        {
            if ((File.GetAttributes(parent) & FileAttributes.ReparsePoint) != 0)
                throw new ProtocolException("COMMAND_BROKER_SCRATCH_REPARSE_POINT");
            parent = Path.GetDirectoryName(parent);
        }
    }

    private static bool IsSha256(string value) =>
        value.Length == 64 && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');

    public sealed record BrokerRequest(
        [property: JsonPropertyName("protocol")] string Protocol,
        [property: JsonPropertyName("request_id")] string RequestId,
        [property: JsonPropertyName("request")] CommandPreparationRequest Request);

    public sealed record BrokerResponse(
        [property: JsonPropertyName("protocol")] string Protocol,
        [property: JsonPropertyName("request_id")] string RequestId,
        [property: JsonPropertyName("status")] string Status,
        [property: JsonPropertyName("prepared_command")] PreparedCommand? PreparedCommand,
        [property: JsonPropertyName("reason_key")] string? ReasonKey);
}
