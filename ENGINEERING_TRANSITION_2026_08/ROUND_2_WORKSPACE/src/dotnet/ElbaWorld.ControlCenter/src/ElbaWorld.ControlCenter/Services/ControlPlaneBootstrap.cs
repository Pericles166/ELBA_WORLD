using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services;

public static class ControlPlaneBootstrap
{
#if ELBA_PACKAGED_CANDIDATE
    private static readonly bool IsPackagedCandidateBuild = true;
#else
    private static readonly bool IsPackagedCandidateBuild = false;
#endif

    public static IControlPlaneFacade CreateFromEnvironment() =>
        Create(AppContext.BaseDirectory, allowEnvironmentOverrides: !IsPackagedCandidateBuild);

    public static IControlPlaneFacade CreateFromBindingDirectory(string applicationBaseDirectory) =>
        Create(applicationBaseDirectory, allowEnvironmentOverrides: false);

    private static IControlPlaneFacade Create(string applicationBaseDirectory, bool allowEnvironmentOverrides)
    {
        string baseDirectory;
        try { baseDirectory = Path.GetFullPath(applicationBaseDirectory); }
        catch (Exception exception) when (exception is ArgumentException or NotSupportedException or PathTooLongException)
        {
            return new UnavailableControlPlaneFacade("APPLICATION_BASE_DIRECTORY_INVALID");
        }

        string packagedBindingPath = Path.Combine(baseDirectory, "control", "control-runtime-binding.json");
        bool packagedBindingPresent = File.Exists(packagedBindingPath);
        bool packagedIdentityPresent = packagedBindingPresent || HasPackagedCandidateMarkers(baseDirectory);
        if (!packagedBindingPresent && (!allowEnvironmentOverrides || packagedIdentityPresent))
            return new UnavailableControlPlaneFacade("PACKAGED_CONTROL_BINDING_MISSING");
        if (packagedBindingPresent && allowEnvironmentOverrides && HasPackagedEnvironmentOverrides())
            return new UnavailableControlPlaneFacade("PACKAGED_ENVIRONMENT_OVERRIDE_PROHIBITED");

        // A packaged candidate is always bootstrapped from its content-bound
        // binding. Ambient development configuration must never shadow it.
        bool readDevelopmentEnvironment = allowEnvironmentOverrides && !packagedBindingPresent;
        // Configuration selects connection inputs only. It never supplies authority.
        string? python = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_PYTHON") : null;
        string? pythonHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_PYTHON_SHA256") : null;
        string? source = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_SOURCE_ROOT") : null;
        string? moduleHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_MODULE_ORIGIN_SHA256") : null;
        string? worldRuntimeHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_WORLD_RUNTIME_MODULE_ORIGIN_SHA256") : null;
        string? ehsHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_EHS_MODULE_ORIGIN_SHA256") : null;
        string? schema = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_SCHEMA_CATALOG") : null;
        string? routes = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_ROUTE_CATALOG") : null;
        string? contract = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_CONTRACT_VERSION") : null;
        string? schemaHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_SCHEMA_SHA256") : null;
        string? routeHash = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_ROUTE_SHA256") : null;
        string? scratch = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_SCRATCH_ROOT") : null;
        string? configuration = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_CONFIGURATION") : null;
        string? principalIdentityPath = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_PRINCIPAL_IDENTITY_PATH") : null;
        string? principalIdentitySha256 = readDevelopmentEnvironment ? Environment.GetEnvironmentVariable("ELBA_CONTROL_PRINCIPAL_IDENTITY_SHA256") : null;
        ICommandDraftProvider? packagedCommandDraftProvider = null;
        string?[] external = [python, pythonHash, source, moduleHash, worldRuntimeHash, ehsHash, schema, routes, contract, schemaHash, routeHash, scratch];
        if (packagedBindingPresent)
        {
            try
            {
                PackagedPathBoundaryValidator.EnsureNoReparseComponents(
                    baseDirectory, packagedBindingPath, "PACKAGED_CONTROL_PATH_REPARSE_POINT");
                byte[] bindingBytes = File.ReadAllBytes(packagedBindingPath);
                using JsonDocument binding = JsonDocument.Parse(bindingBytes);
                JsonElement root = binding.RootElement;
                PackagedBrokerConfiguration? brokerConfiguration = ValidatePackagedBindingDocument(baseDirectory, bindingBytes, root);
                string controlRoot = Path.GetFullPath(Path.Combine(baseDirectory, "control"));
                python = ResolvePackaged(controlRoot, root.GetProperty("python_executable").GetString());
                pythonHash = root.GetProperty("python_sha256").GetString();
                source = ResolvePackaged(controlRoot, root.GetProperty("python_source_root").GetString());
                moduleHash = root.GetProperty("control_module_origin_sha256").GetString();
                worldRuntimeHash = root.GetProperty("world_runtime_module_origin_sha256").GetString();
                ehsHash = root.GetProperty("ehs_module_origin_sha256").GetString();
                schema = ResolvePackaged(controlRoot, root.GetProperty("schema_catalog").GetString());
                routes = ResolvePackaged(controlRoot, root.GetProperty("route_catalog").GetString());
                contract = root.GetProperty("contract_version").GetString();
                schemaHash = root.GetProperty("schema_catalog_sha256").GetString();
                routeHash = root.GetProperty("route_catalog_sha256").GetString();
                scratch = Path.Combine(Path.GetTempPath(), "ELBA_WORLD", "ControlCenterV3", root.GetProperty("binding_id").GetString() ?? "default");
                if (brokerConfiguration is not null)
                    packagedCommandDraftProvider = new ExternalCommandDraftProvider(
                        ResolvePackaged(controlRoot, brokerConfiguration.Executable), brokerConfiguration.ExecutableSha256);
            }
            catch (Exception exception) when (exception is IOException or JsonException or InvalidOperationException or ArgumentException
                or KeyNotFoundException or UnauthorizedAccessException or CryptographicException or ProtocolException)
            {
                return new UnavailableControlPlaneFacade("PACKAGED_CONTROL_BINDING_INVALID");
            }
        }
        else if (external.All(string.IsNullOrWhiteSpace))
        {
            return new UnavailableControlPlaneFacade("CONTROL_CONFIGURATION_MISSING");
        }
        else if (external.Any(string.IsNullOrWhiteSpace))
        {
            return new UnavailableControlPlaneFacade("CONTROL_CONFIGURATION_PARTIAL");
        }
        // Bind the client component to the GUI assembly itself. In the
        // app-local framework bundle Environment.ProcessPath is dotnet.exe,
        // which is a runtime host identity rather than the Control Center.
        string executable = typeof(ControlPlaneBootstrap).Assembly.Location;
        if (!Path.IsPathFullyQualified(executable) || !File.Exists(executable))
            return new UnavailableControlPlaneFacade("GUI_EXECUTABLE_IDENTITY_UNAVAILABLE");
        string executableHash = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(executable)));
        var clientIdentity = new ClientComponentIdentity(
            TypedRef.Object("urn:elba:component:elba-world-v3-control-center", "3.0.0", executableHash),
            executableHash);
        try
        {
            ClientRouteCatalog verifiedRoutes = ClientRouteCatalog.Load(routes!);
            TypedRef? principalContextRef = LoadPrincipalContext(principalIdentityPath, principalIdentitySha256);
            var options = new ControlPlaneLaunchOptions(
                python!, pythonHash!, source!, moduleHash!, worldRuntimeHash!, ehsHash!, schema!, routes!,
                new ProtocolIdentity("3.0", contract!, schemaHash!, routeHash!),
                clientIdentity,
                verifiedRoutes.Capabilities,
                scratch!, configuration, principalContextRef);
            ICommandDraftProvider? commandDraftProvider = packagedBindingPresent
                ? packagedCommandDraftProvider
                : readDevelopmentEnvironment ? CreateCommandDraftProviderFromEnvironment() : null;
            return new HostedControlPlaneFacade(options, commandDraftProvider);
        }
        catch (Exception exception) when (exception is IOException or JsonException or InvalidOperationException or ArgumentException or ProtocolException)
        {
            return new UnavailableControlPlaneFacade("CONTROL_CONFIGURATION_INVALID");
        }
    }

    private static bool HasPackagedEnvironmentOverrides()
    {
        foreach (System.Collections.DictionaryEntry item in Environment.GetEnvironmentVariables())
        {
            string name = item.Key?.ToString() ?? string.Empty;
            string value = item.Value?.ToString() ?? string.Empty;
            if (string.IsNullOrWhiteSpace(value)) continue;
            if (name.StartsWith("ELBA_CONTROL_", StringComparison.OrdinalIgnoreCase)
                || name.StartsWith("ELBA_COMMAND_BROKER_", StringComparison.OrdinalIgnoreCase)
                || string.Equals(name, "ELBA_WORLD_RUNTIME_MODULE_ORIGIN_SHA256", StringComparison.OrdinalIgnoreCase)
                || string.Equals(name, "ELBA_EHS_MODULE_ORIGIN_SHA256", StringComparison.OrdinalIgnoreCase))
                return true;
        }
        return false;
    }

    private static bool HasPackagedCandidateMarkers(string baseDirectory) =>
        File.Exists(Path.Combine(baseDirectory, "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json"))
        || File.Exists(Path.Combine(baseDirectory, "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json.p7s"))
        || Directory.Exists(Path.Combine(baseDirectory, "release-metadata"));

    private static string ResolvePackaged(string controlRoot, string? relative)
    {
        return PackagedPathBoundaryValidator.ResolveExistingInside(
            controlRoot,
            relative ?? string.Empty,
            "PACKAGED_CONTROL_PATH_INVALID_OR_REPARSE_POINT");
    }

    private static PackagedBrokerConfiguration? ValidatePackagedBindingDocument(string baseDirectory, byte[] bindingBytes, JsonElement root)
    {
        PackagedControlBindingValidation validated = PackagedControlBindingValidator.Validate(root);
        PackagedCommandBrokerBinding broker = validated.CommandBroker;
        string brokerStatus = broker.Status;
        string? brokerProtocol = broker.Protocol;
        string? brokerExecutable = broker.Executable;
        string? brokerSha256 = broker.ExecutableSha256;
        bool brokerProvisioned = broker.IsProvisioned;
        string recomputed = validated.BindingId;

        string manifestPath = Path.Combine(baseDirectory, "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json");
        if (!File.Exists(manifestPath)) throw new ProtocolException("PACKAGED_CANDIDATE_MANIFEST_MISSING");
        byte[] manifestBytes = File.ReadAllBytes(manifestPath);
        using JsonDocument manifest = JsonDocument.Parse(manifestBytes);
        JsonElement manifestRoot = manifest.RootElement;
        if (manifestRoot.GetProperty("schema_version").GetString() != "2.0.0"
            || manifestRoot.GetProperty("product").GetString() != "ELBA WORLD V3 Control Center"
            || manifestRoot.GetProperty("version").GetString() != "3.0.0"
            || manifestRoot.GetProperty("predecessor_commit").GetString() != "acbc07e266adbb62281e6748fe21aa84b0451c0c"
            || manifestRoot.GetProperty("predecessor_tag").GetString() != "round2/wp15-control-plane-integration-hardened"
            || manifestRoot.GetProperty("wp15_origin_commit").GetString() != "0e76b39ad6f93a1f51bd203f3d79816c02898247"
            || manifestRoot.GetProperty("wp15_origin_tag").GetString() != "round2/wp15-control-plane-complete"
            || manifestRoot.GetProperty("implementation_source_commit").GetString() != root.GetProperty("implementation_source_commit").GetString()
            || manifestRoot.GetProperty("implementation_source_tree").GetString() != root.GetProperty("implementation_source_tree").GetString()
            || manifestRoot.GetProperty("acceptance_tag").GetString() != "round2/wp16-control-center-complete"
            || manifestRoot.GetProperty("acceptance_tag_binding").GetString() != "FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT"
            || manifestRoot.GetProperty("command_broker_status").GetString() != brokerStatus
            || manifestRoot.GetProperty("control_binding_id").GetString() != recomputed
            || manifestRoot.GetProperty("activation_authorized").GetBoolean()
            || manifestRoot.GetProperty("production_install_authorized").GetBoolean()
            || manifestRoot.GetProperty("production_pointer_switch_authorized").GetBoolean())
            throw new ProtocolException("PACKAGED_CANDIDATE_MANIFEST_INVALID");
        JsonElement bindingMember = manifestRoot.GetProperty("members").EnumerateArray().SingleOrDefault(item =>
            item.GetProperty("path").GetString() == "control/control-runtime-binding.json");
        if (bindingMember.ValueKind != JsonValueKind.Object
            || bindingMember.GetProperty("size").GetInt64() != bindingBytes.LongLength
            || bindingMember.GetProperty("sha256").GetString() != Convert.ToHexStringLower(SHA256.HashData(bindingBytes)))
            throw new ProtocolException("PACKAGED_CONTROL_BINDING_MANIFEST_DRIFT");
        string? signatureStatus = manifestRoot.GetProperty("signature_status").GetString();
        if (signatureStatus == "UNSIGNED_DEVELOPMENT_CANDIDATE")
        {
            if (manifestRoot.GetProperty("release_eligible").GetBoolean()
                || manifestRoot.GetProperty("release_acceptance").GetString() != "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"
                || brokerProvisioned)
                throw new ProtocolException("PACKAGED_UNSIGNED_STATUS_INVALID");
        }
        else if (signatureStatus == "AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED")
        {
            string signatureName = manifestRoot.GetProperty("release_signature").GetString()
                ?? throw new ProtocolException("PACKAGED_RELEASE_SIGNATURE_MISSING");
            string signaturePath = ResolvePackaged(baseDirectory, signatureName);
            var cms = new System.Security.Cryptography.Pkcs.SignedCms();
            cms.Decode(File.ReadAllBytes(signaturePath));
            cms.CheckSignature(verifySignatureOnly: false);
            string expectedSigner = manifestRoot.GetProperty("release_signer_thumbprint").GetString() ?? string.Empty;
            string trustPolicyPath = Path.Combine(baseDirectory, "release-metadata", "RELEASE_SIGNING_TRUST_POLICY.json");
            if (!File.Exists(trustPolicyPath)) throw new ProtocolException("PACKAGED_RELEASE_TRUST_POLICY_MISSING");
            byte[] trustPolicyBytes = File.ReadAllBytes(trustPolicyPath);
            string trustPolicySha256 = Convert.ToHexStringLower(SHA256.HashData(trustPolicyBytes));
            JsonElement trustMember = manifestRoot.GetProperty("members").EnumerateArray().SingleOrDefault(item =>
                item.GetProperty("path").GetString() == "release-metadata/RELEASE_SIGNING_TRUST_POLICY.json");
            using JsonDocument trustDocument = JsonDocument.Parse(trustPolicyBytes);
            JsonElement trust = trustDocument.RootElement;
            string authoritySigner = trust.GetProperty("authority_signer_thumbprint").GetString() ?? string.Empty;
            string authorityArtifact = trust.GetProperty("authority_artifact_sha256").GetString() ?? string.Empty;
            if (cms.SignerInfos.Count != 1
                || !string.Equals(cms.SignerInfos[0].Certificate?.Thumbprint, expectedSigner, StringComparison.Ordinal)
                || !cms.ContentInfo.Content.AsSpan().SequenceEqual(manifestBytes)
                || trustMember.ValueKind != JsonValueKind.Object
                || trustMember.GetProperty("sha256").GetString() != trustPolicySha256
                || trustMember.GetProperty("size").GetInt64() != trustPolicyBytes.LongLength
                || manifestRoot.GetProperty("release_signing_trust_policy_sha256").GetString() != trustPolicySha256
                || trust.GetProperty("schema_version").GetString() != "elba.release-signing-trust-policy.v1"
                || trust.GetProperty("status").GetString() != "ACTIVE"
                || trust.GetProperty("product").GetString() != "ELBA WORLD V3 Control Center"
                || !trust.GetProperty("release_candidate_signing_authorized").GetBoolean()
                || trust.GetProperty("A0_ACTIVATION_AUTHORIZED").GetBoolean()
                || !string.Equals(trust.GetProperty("certificate_thumbprint").GetString(), expectedSigner, StringComparison.Ordinal)
                || manifestRoot.GetProperty("signing_authority_artifact_sha256").GetString() != authorityArtifact)
                throw new ProtocolException("PACKAGED_RELEASE_SIGNATURE_INVALID");
            BootstrapReleaseTrustAnchorValidator.Validate(
                baseDirectory,
                BootstrapReleaseTrustAnchorValidator.DefaultAnchorPath,
                trustPolicySha256,
                expectedSigner,
                authoritySigner,
                authorityArtifact);
        }
        else throw new ProtocolException("PACKAGED_SIGNATURE_STATUS_INVALID");

        if (!brokerProvisioned) return null;
        string controlRoot = Path.Combine(baseDirectory, "control");
        string brokerPath = ResolvePackaged(controlRoot, brokerExecutable);
        byte[] brokerBytes = File.ReadAllBytes(brokerPath);
        string actualBrokerHash = Convert.ToHexStringLower(SHA256.HashData(brokerBytes));
        string brokerMemberPath = $"control/{brokerExecutable!.Replace('\\', '/')}";
        JsonElement brokerMember = manifestRoot.GetProperty("members").EnumerateArray().SingleOrDefault(item =>
            item.GetProperty("path").GetString() == brokerMemberPath);
        if (brokerMember.ValueKind != JsonValueKind.Object
            || brokerMember.GetProperty("sha256").GetString() != brokerSha256
            || brokerMember.GetProperty("sha256").GetString() != actualBrokerHash
            || brokerMember.GetProperty("size").GetInt64() != brokerBytes.LongLength)
            throw new ProtocolException("PACKAGED_COMMAND_BROKER_MEMBER_INVALID");
        return new PackagedBrokerConfiguration(brokerExecutable!, brokerSha256!);
    }

    private sealed record PackagedBrokerConfiguration(string Executable, string ExecutableSha256);

    private static ICommandDraftProvider? CreateCommandDraftProviderFromEnvironment()
    {
        string? executable = Environment.GetEnvironmentVariable("ELBA_COMMAND_BROKER_EXECUTABLE");
        string? sha256 = Environment.GetEnvironmentVariable("ELBA_COMMAND_BROKER_SHA256");
        string? protocol = Environment.GetEnvironmentVariable("ELBA_COMMAND_BROKER_PROTOCOL");
        string?[] values = [executable, sha256, protocol];
        if (values.All(string.IsNullOrWhiteSpace)) return null;
        if (values.Any(string.IsNullOrWhiteSpace) || protocol != ExternalCommandDraftProvider.Protocol) return null;
        try { return new ExternalCommandDraftProvider(executable!, sha256!); }
        catch (Exception exception) when (exception is IOException or ArgumentException or ProtocolException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    private static TypedRef? LoadPrincipalContext(string? pathValue, string? expectedSha256)
    {
        if (string.IsNullOrWhiteSpace(pathValue) && string.IsNullOrWhiteSpace(expectedSha256)) return null;
        // A caller-supplied JSON document plus a caller-supplied digest proves
        // integrity only; it does not authenticate the principal.  Production
        // remains unassigned until a package-bound authentication broker is
        // provisioned.  Never turn this legacy environment pair into identity.
        throw new ProtocolException("PRINCIPAL_AUTHENTICATION_REQUIRED");
    }
}

public sealed class HostedControlPlaneFacade(ControlPlaneLaunchOptions options, ICommandDraftProvider? commandDraftProvider = null) : IControlPlaneFacade
{
    private readonly SemaphoreSlim _gate = new(1, 1);
    private ControlPlaneProcessHost? _host;
    private ControlPlaneFacade? _inner;
    private string _connectionState = "CONNECTING";
    private int _disposeState;
    public string ConnectionState => _connectionState;
    public bool HasCommandSigningContext => _inner?.HasCommandSigningContext ?? false;
    public TypedRef? SessionRef => _inner?.SessionRef;
    public int? HostedProcessIdForDiagnostics => _host?.ProcessId;
    public event EventHandler? ConnectionStateChanged;

    private void SetConnectionState(string value)
    {
        if (string.Equals(_connectionState, value, StringComparison.Ordinal)) return;
        _connectionState = value;
        ConnectionStateChanged?.Invoke(this, EventArgs.Empty);
    }

    private async Task<ControlPlaneFacade> GetForReadAsync(CancellationToken cancellationToken)
    {
        if (_inner?.ConnectionState == "CONNECTED") return _inner;
        await _gate.WaitAsync(cancellationToken);
        try
        {
            ThrowIfDisposed();
            if (_inner?.ConnectionState == "CONNECTED") return _inner;
            await DisposeCurrentLockedAsync();
            try
            {
                ControlPlaneProcessHost host = await ControlPlaneProcessHost.StartAsync(options, cancellationToken);
                var inner = new ControlPlaneFacade(host.Client, commandDraftProvider);
                host.UnexpectedExit += OnUnexpectedExit;
                inner.ConnectionStateChanged += OnInnerConnectionStateChanged;
                _host = host;
                _inner = inner;
                if (inner.ConnectionState != "CONNECTED")
                    throw new ProtocolException("CONTROL_PLANE_SESSION_UNAVAILABLE");
                SetConnectionState("CONNECTED");
                return inner;
            }
            catch
            {
                await DisposeCurrentLockedAsync();
                SetConnectionState("DEGRADED");
                throw;
            }
        }
        finally { _gate.Release(); }
    }

    public async Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken) =>
        await (await GetForReadAsync(cancellationToken)).QueryPageAsync(serviceId, operationId, snapshotToken, cancellationToken);

    public async Task<FunctionalPageProjection> QueryAsync(QueryInvocation invocation, CancellationToken cancellationToken) =>
        await (await GetForReadAsync(cancellationToken)).QueryAsync(invocation, cancellationToken);

    public async Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken) =>
        await (await GetForReadAsync(cancellationToken)).PrepareCommandAsync(request, cancellationToken);

    public async Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken)
    {
        ThrowIfDisposed();
        // A command is never used as a trigger to start or restart a session:
        // the exact signed envelope may be submitted once only to the already
        // established, healthy control-plane connection.
        ControlPlaneFacade? inner = _inner;
        if (inner?.ConnectionState != "CONNECTED")
            throw new ProtocolException("CONTROL_PLANE_SESSION_REQUIRED");
        return await inner.SubmitAsync(envelope, cancellationToken);
    }

    private void OnUnexpectedExit(object? sender, EventArgs e) => SetConnectionState("DEGRADED");

    private void OnInnerConnectionStateChanged(object? sender, EventArgs e)
    {
        if (_inner?.ConnectionState != "CONNECTED") SetConnectionState("DEGRADED");
    }

    private async Task DisposeCurrentLockedAsync()
    {
        ControlPlaneFacade? inner = _inner;
        ControlPlaneProcessHost? host = _host;
        _inner = null;
        _host = null;
        if (inner is not null) inner.ConnectionStateChanged -= OnInnerConnectionStateChanged;
        if (host is not null)
        {
            host.UnexpectedExit -= OnUnexpectedExit;
            await host.DisposeAsync();
        }
        else if (inner is not null)
        {
            await inner.DisposeAsync();
        }
    }

    private void ThrowIfDisposed()
    {
        if (Volatile.Read(ref _disposeState) != 0) throw new ObjectDisposedException(nameof(HostedControlPlaneFacade));
    }

    public async ValueTask DisposeAsync()
    {
        if (Interlocked.Exchange(ref _disposeState, 1) != 0) return;
        await _gate.WaitAsync(CancellationToken.None);
        try { await DisposeCurrentLockedAsync(); }
        finally
        {
            SetConnectionState("DEGRADED");
            _gate.Release();
            _gate.Dispose();
        }
    }
}
