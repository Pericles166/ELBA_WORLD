using System.Buffers.Binary;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;

namespace ElbaWorld.ControlCenter.Services.Transport;

public sealed record ControlPlaneLaunchOptions(
    string PythonExecutable,
    string ExpectedPythonSha256,
    string PythonSourceRoot,
    string ExpectedModuleOriginSha256,
    string ExpectedWorldRuntimeModuleOriginSha256,
    string ExpectedEhsModuleOriginSha256,
    string SchemaCatalogPath,
    string RouteCatalogPath,
    ProtocolIdentity ExpectedIdentity,
    ClientComponentIdentity ClientIdentity,
    IReadOnlyCollection<string> RequiredCapabilities,
    string ScratchRoot,
    string? ConfigurationPath = null,
    TypedRef? PrincipalContextRef = null);

public sealed class BoundedDiagnosticBuffer(int maximumEntries)
{
    private readonly ConcurrentQueue<string> _entries = new();
    public IReadOnlyList<string> Entries => _entries.ToArray();
    public void Add(string line)
    {
        byte[] bytes = Encoding.UTF8.GetBytes(line);
        _entries.Enqueue($"sha256:{Convert.ToHexStringLower(SHA256.HashData(bytes))};utf8_length:{bytes.Length}");
        while (_entries.Count > maximumEntries) _entries.TryDequeue(out _);
    }
}

public sealed class ControlPlaneProcessHost : IAsyncDisposable
{
    public const int MaximumDiagnosticEntries = 32;
    private readonly Process _process;
    private readonly CancellationTokenSource _stderrCancellation = new();
    private readonly BoundedDiagnosticBuffer _stderrDiagnostics = new(MaximumDiagnosticEntries);
    private readonly Task _stderrDrainTask;
    private int _disposeState;
    public ControlPlaneClient Client { get; }
    public int ProcessId => _process.Id;
    public IReadOnlyList<string> DiagnosticStderrDigests => _stderrDiagnostics.Entries;
    public event EventHandler? UnexpectedExit;

    private ControlPlaneProcessHost(Process process, ControlPlaneClient client)
    {
        _process = process;
        Client = client;
        _process.EnableRaisingEvents = true;
        _process.Exited += OnProcessExited;
        _stderrDrainTask = DrainStandardErrorAsync(_stderrCancellation.Token);
    }

    public static async Task<ControlPlaneProcessHost> StartAsync(ControlPlaneLaunchOptions options, CancellationToken cancellationToken)
    {
        string python = Path.GetFullPath(options.PythonExecutable);
        if (!Path.IsPathFullyQualified(python) || !File.Exists(python)) throw new ProtocolException("CONTROL_EXECUTABLE_NOT_FOUND");
        string actualHash = await HashFileAsync(python, cancellationToken);
        if (!string.Equals(actualHash, options.ExpectedPythonSha256, StringComparison.OrdinalIgnoreCase)) throw new ProtocolException("CONTROL_EXECUTABLE_DRIFTED");

        string source = Path.GetFullPath(options.PythonSourceRoot);
        string packageRoot = Path.Combine(source, "elba_control");
        string worldRuntimeRoot = Path.Combine(source, "elba_world_runtime");
        string ehsRoot = Path.Combine(source, "elba_ehs");
        string schema = Path.GetFullPath(options.SchemaCatalogPath);
        string routesPath = Path.GetFullPath(options.RouteCatalogPath);
        if (!Directory.Exists(packageRoot) || !Directory.Exists(worldRuntimeRoot) || !Directory.Exists(ehsRoot)
            || !File.Exists(schema) || !File.Exists(routesPath)) throw new ProtocolException("CONTROL_INPUT_NOT_FOUND");
        string moduleOrigin = await HashModuleOriginAsync(packageRoot, cancellationToken);
        if (!string.Equals(moduleOrigin, options.ExpectedModuleOriginSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("MODULE_ORIGIN_DRIFT");
        if (!string.Equals(await HashModuleOriginAsync(worldRuntimeRoot, cancellationToken), options.ExpectedWorldRuntimeModuleOriginSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("WORLD_RUNTIME_MODULE_ORIGIN_DRIFT");
        if (!string.Equals(await HashModuleOriginAsync(ehsRoot, cancellationToken), options.ExpectedEhsModuleOriginSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("EHS_MODULE_ORIGIN_DRIFT");
        if (!string.Equals(await HashFileAsync(schema, cancellationToken), options.ExpectedIdentity.SchemaCatalogSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("SCHEMA_CATALOG_DRIFTED");

        ClientRouteCatalog routeCatalog = ClientRouteCatalog.Load(routesPath);
        if (!string.Equals(routeCatalog.Sha256, options.ExpectedIdentity.RouteCatalogSha256, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("ROUTE_CATALOG_DRIFTED");
        if (routeCatalog.ContractVersion != options.ExpectedIdentity.ContractVersion)
            throw new ProtocolException("ROUTE_CONTRACT_VERSION_DRIFTED");

        string scratch = ValidateScratchRoot(options.ScratchRoot);
        (string configurationSha256, string profile) = await ValidateConfigurationAsync(options.ConfigurationPath, schema, cancellationToken);
        Directory.CreateDirectory(scratch);
        ValidateNoReparseComponents(scratch, Path.GetFullPath(Path.GetTempPath()));
        var start = new ProcessStartInfo
        {
            FileName = python,
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            WorkingDirectory = scratch,
        };
        start.ArgumentList.Add("-m");
        start.ArgumentList.Add("elba_control.server");
        start.ArgumentList.Add("--schema-catalog");
        start.ArgumentList.Add(schema);
        start.ArgumentList.Add("--route-catalog");
        start.ArgumentList.Add(routesPath);
        start.ArgumentList.Add("--state-root");
        start.ArgumentList.Add(Path.Combine(scratch, "control-plane"));
        start.ArgumentList.Add("--allow-local-state-root");
        if (!string.IsNullOrWhiteSpace(options.ConfigurationPath))
        {
            string configuration = Path.GetFullPath(options.ConfigurationPath);
            if (!File.Exists(configuration)) throw new ProtocolException("CONTROL_CONFIGURATION_NOT_FOUND");
            start.ArgumentList.Add("--config");
            start.ArgumentList.Add(configuration);
        }
        string? systemRoot = Environment.GetEnvironmentVariable("SystemRoot");
        start.Environment.Clear();
        if (!string.IsNullOrWhiteSpace(systemRoot)) start.Environment["SystemRoot"] = systemRoot;
        start.Environment["PYTHONPATH"] = source;
        start.Environment["PYTHONUTF8"] = "1";
        start.Environment["PYTHONDONTWRITEBYTECODE"] = "1";
        start.Environment["TEMP"] = scratch;
        start.Environment["TMP"] = scratch;

        var process = Process.Start(start) ?? throw new ProtocolException("CONTROL_PROCESS_START_FAILED");
        string stateRoot = Path.GetFullPath(Path.Combine(scratch, "control-plane"));
        string stateBindingSha256 = CanonicalJson.Sha256(JsonSerializer.SerializeToElement(new
        {
            boundary_kind = "EXPLICIT_LOCAL_TEMP_CONTROL_STATE",
            resolved_state_root = stateRoot,
            configuration_sha256 = configurationSha256,
            profile,
        }, ProtocolJson.Options));
        string serverComponentSha256 = CanonicalJson.Sha256(JsonSerializer.SerializeToElement(new
        {
            component_id = "urn:elba:component:elba-control-plane",
            component_version = "3.0.0",
            process_id = process.Id,
            executable_sha256 = options.ExpectedPythonSha256,
            module_origin_sha256 = options.ExpectedModuleOriginSha256,
            route_catalog_sha256 = options.ExpectedIdentity.RouteCatalogSha256,
            schema_catalog_sha256 = options.ExpectedIdentity.SchemaCatalogSha256,
            configuration_binding_sha256 = stateBindingSha256,
        }, ProtocolJson.Options));
        TypedRef principalContextRef = options.PrincipalContextRef
            ?? TypedRef.Object("urn:elba:principal:unassigned-local-operator", "1", new string('0', 64));
        var client = new ControlPlaneClient(
            process.StandardOutput.BaseStream,
            process.StandardInput.BaseStream,
            routeCatalog,
            options.ExpectedIdentity,
            options.ClientIdentity,
            options.ExpectedPythonSha256,
            serverComponentSha256,
            principalContextRef);
        var host = new ControlPlaneProcessHost(process, client);
        IReadOnlyCollection<string> required = options.RequiredCapabilities.Count == 0
            ? routeCatalog.Capabilities
            : options.RequiredCapabilities;
        try
        {
            await host.Client.HandshakeAsync(required, cancellationToken);
            if (!string.Equals(await HashFileAsync(python, cancellationToken), options.ExpectedPythonSha256, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(await HashModuleOriginAsync(packageRoot, cancellationToken), options.ExpectedModuleOriginSha256, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(await HashModuleOriginAsync(worldRuntimeRoot, cancellationToken), options.ExpectedWorldRuntimeModuleOriginSha256, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(await HashModuleOriginAsync(ehsRoot, cancellationToken), options.ExpectedEhsModuleOriginSha256, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(await HashFileAsync(schema, cancellationToken), options.ExpectedIdentity.SchemaCatalogSha256, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(await HashFileAsync(routesPath, cancellationToken), options.ExpectedIdentity.RouteCatalogSha256, StringComparison.OrdinalIgnoreCase)
                || (!string.IsNullOrWhiteSpace(options.ConfigurationPath)
                    && !string.Equals(await HashFileAsync(Path.GetFullPath(options.ConfigurationPath), cancellationToken), configurationSha256, StringComparison.OrdinalIgnoreCase)))
                throw new ProtocolException("CONTROL_INPUT_DRIFT_DURING_HANDSHAKE");
            return host;
        }
        catch
        {
            await host.DisposeAsync();
            throw;
        }
    }

    public static async Task<string> HashModuleOriginAsync(string packageRoot, CancellationToken cancellationToken)
    {
        string root = Path.GetFullPath(packageRoot).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        if (!Directory.Exists(root)) throw new ProtocolException("CONTROL_INPUT_NOT_FOUND");
        string[] files = Directory.GetFiles(root, "*.py", SearchOption.AllDirectories)
            .OrderBy(path => Path.GetRelativePath(root, path).Replace('\\', '/'), StringComparer.Ordinal)
            .ToArray();
        using IncrementalHash digest = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        foreach (string file in files)
        {
            cancellationToken.ThrowIfCancellationRequested();
            string relative = Path.GetRelativePath(root, file).Replace('\\', '/');
            byte[] name = Encoding.UTF8.GetBytes(relative);
            byte[] length = new byte[4];
            BinaryPrimitives.WriteUInt32BigEndian(length, checked((uint)name.Length));
            digest.AppendData(length);
            digest.AppendData(name);
            digest.AppendData(Convert.FromHexString(await HashFileAsync(file, cancellationToken)));
        }
        return Convert.ToHexStringLower(digest.GetHashAndReset());
    }

    public static string ValidateScratchRoot(string scratchRoot)
    {
        if (string.IsNullOrWhiteSpace(scratchRoot)) throw new ProtocolException("LOCAL_STATE_ROOT_INVALID");
        string temp = Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string scratch = Path.GetFullPath(scratchRoot).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string boundary = temp + Path.DirectorySeparatorChar;
        if (scratch.Equals(temp, StringComparison.OrdinalIgnoreCase)
            || !scratch.StartsWith(boundary, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException("LOCAL_STATE_ROOT_OUTSIDE_TEMP");
        if (File.Exists(scratch)) throw new ProtocolException("LOCAL_STATE_ROOT_INVALID");
        ValidateNoReparseComponents(scratch, temp);
        return scratch;
    }

    private static void ValidateNoReparseComponents(string scratch, string temp)
    {
        string? cursor = scratch;
        while (cursor is not null && cursor.StartsWith(temp, StringComparison.OrdinalIgnoreCase))
        {
            if ((File.Exists(cursor) || Directory.Exists(cursor))
                && (File.GetAttributes(cursor) & FileAttributes.ReparsePoint) != 0)
                throw new ProtocolException("LOCAL_STATE_ROOT_REPARSE_POINT");
            if (cursor.Equals(temp, StringComparison.OrdinalIgnoreCase)) break;
            cursor = Path.GetDirectoryName(cursor);
        }
    }

    private static async Task<string> HashFileAsync(string path, CancellationToken cancellationToken)
    {
        await using FileStream stream = File.OpenRead(path);
        return Convert.ToHexStringLower(await SHA256.HashDataAsync(stream, cancellationToken));
    }

    private static async Task<(string ConfigurationSha256, string Profile)> ValidateConfigurationAsync(
        string? configurationPath,
        string schemaCatalogPath,
        CancellationToken cancellationToken)
    {
        if (string.IsNullOrWhiteSpace(configurationPath))
        {
            JsonElement defaults = JsonSerializer.SerializeToElement(new { profile = "NONOFFICIAL_DEVELOPMENT", projection_catalog = (string?)null }, ProtocolJson.Options);
            return (CanonicalJson.Sha256(defaults), "NONOFFICIAL_DEVELOPMENT");
        }
        string configuration = Path.GetFullPath(configurationPath);
        string workspace = Directory.GetParent(Directory.GetParent(Path.GetDirectoryName(schemaCatalogPath)!)!.FullName)!.FullName;
        string boundary = workspace.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
        if (!configuration.StartsWith(boundary, StringComparison.OrdinalIgnoreCase) || !File.Exists(configuration))
            throw new ProtocolException("CONTROL_CONFIGURATION_BOUNDARY_INVALID");
        ValidateNoReparseComponents(configuration, workspace);
        byte[] raw = await File.ReadAllBytesAsync(configuration, cancellationToken);
        using JsonDocument document = JsonDocument.Parse(raw);
        JsonElement root = document.RootElement;
        string[] fields = root.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
        if (fields.Except(new[] { "configuration_version", "profile", "projection_catalog" }, StringComparer.Ordinal).Any())
            throw new ProtocolException("CONTROL_CONFIGURATION_INVALID");
        string profile = root.TryGetProperty("profile", out JsonElement profileElement) ? profileElement.GetString() ?? string.Empty : "NONOFFICIAL_DEVELOPMENT";
        if (profile is not ("NONOFFICIAL_DEVELOPMENT" or "READ_ONLY_INSPECTION")) throw new ProtocolException("CONTROL_CONFIGURATION_INVALID");
        return (Convert.ToHexStringLower(SHA256.HashData(raw)), profile);
    }

    private async Task DrainStandardErrorAsync(CancellationToken cancellationToken)
    {
        try
        {
            while (true)
            {
                string? line = await _process.StandardError.ReadLineAsync(cancellationToken);
                if (line is null) return;
                _stderrDiagnostics.Add(line);
            }
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested) { }
        catch (ObjectDisposedException) when (Volatile.Read(ref _disposeState) != 0) { }
        catch (IOException) when (Volatile.Read(ref _disposeState) != 0) { }
    }

    private void OnProcessExited(object? sender, EventArgs e)
    {
        Client.NotifyTransportClosed();
        if (Volatile.Read(ref _disposeState) == 0)
            UnexpectedExit?.Invoke(this, EventArgs.Empty);
    }

    public async ValueTask DisposeAsync()
    {
        if (Interlocked.Exchange(ref _disposeState, 1) != 0) return;
        _process.Exited -= OnProcessExited;
        await Client.DisposeAsync();
        try
        {
            if (!_process.HasExited) _process.Kill(entireProcessTree: true);
            await _process.WaitForExitAsync(CancellationToken.None);
        }
        catch (InvalidOperationException) { }
        finally
        {
            _stderrCancellation.Cancel();
            try { await _stderrDrainTask; }
            catch (IOException) { }
            _stderrCancellation.Dispose();
            _process.Dispose();
        }
    }
}
