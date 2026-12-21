using System.Security.Cryptography;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.ViewModels;

if (args.Length == 2 && args[0] == "--elba-command-draft-broker" && args[1] == ExternalCommandDraftProvider.Protocol)
{
    await ElbaWorld.ControlCenter.IntegrationTests.CommandBrokerFixture.RunAsync();
    return;
}

static string FindWorkspace()
{
    DirectoryInfo? current = new(Directory.GetCurrentDirectory());
    while (current is not null)
    {
        if (File.Exists(Path.Combine(current.FullName, "contracts", "v3", "protocol", "route-catalog.json"))) return current.FullName;
        current = current.Parent;
    }
    throw new DirectoryNotFoundException("Round-2 workspace not found.");
}

static string FindPython()
{
    string? configured = Environment.GetEnvironmentVariable("ELBA_TEST_PYTHON");
    string[] candidates = [configured ?? string.Empty, @"D:\Python\python.exe", @"C:\Python313\python.exe"];
    return candidates.FirstOrDefault(File.Exists)
        ?? throw new FileNotFoundException("A preinstalled Python interpreter is required; the test never installs one.");
}

static string Sha256File(string path) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
static void Assert(bool value, string name)
{
    if (!value) throw new InvalidOperationException($"FAIL: {name}");
    Console.WriteLine($"PASS: {name}");
}

string workspace = FindWorkspace();
string catalogPath = Path.Combine(workspace, "contracts", "v3", "protocol", "route-catalog.json");
string schemaPath = Path.Combine(workspace, "contracts", "v3", "schema_catalog.json");
string sourceRoot = Path.Combine(workspace, "src", "python");
string python = FindPython();
ClientRouteCatalog routes = ClientRouteCatalog.Load(catalogPath);
string executable = Environment.ProcessPath ?? typeof(ControlPlaneFacade).Assembly.Location;
string executableHash = Sha256File(executable);
var identity = new ProtocolIdentity("3.0", routes.ContractVersion, Sha256File(schemaPath), routes.Sha256);
var clientIdentity = new ClientComponentIdentity(
    TypedRef.Object("urn:elba:component:wp16-real-integration-client", "3.0.0", executableHash),
    executableHash);
string scratch = Path.Combine(Path.GetTempPath(), "elba-world", "wp16-control-integration", Guid.NewGuid().ToString("N"));
string forbiddenScratch = Path.Combine(workspace, "wp16-forbidden-state-probe-" + Guid.NewGuid().ToString("N"));

try
{
    bool forbiddenRejected = false;
    try { ControlPlaneProcessHost.ValidateScratchRoot(forbiddenScratch); }
    catch (ProtocolException exception) { forbiddenRejected = exception.ReasonKey == "LOCAL_STATE_ROOT_OUTSIDE_TEMP"; }
    Assert(forbiddenRejected && !Directory.Exists(forbiddenScratch), "external-project-state-root-rejected-before-write");

    var options = new ControlPlaneLaunchOptions(
        python,
        Sha256File(python),
        sourceRoot,
        await ControlPlaneProcessHost.HashModuleOriginAsync(Path.Combine(sourceRoot, "elba_control"), CancellationToken.None),
        await ControlPlaneProcessHost.HashModuleOriginAsync(Path.Combine(sourceRoot, "elba_world_runtime"), CancellationToken.None),
        await ControlPlaneProcessHost.HashModuleOriginAsync(Path.Combine(sourceRoot, "elba_ehs"), CancellationToken.None),
        schemaPath,
        catalogPath,
        identity,
        clientIdentity,
        routes.Capabilities,
        scratch);
    await using ControlPlaneProcessHost host = await ControlPlaneProcessHost.StartAsync(options, CancellationToken.None);
    Assert(host.Client.IsConnected, "real-control-process-canonical-handshake");
    Assert(host.Client.NegotiatedIdentity == identity, "canonical-protocol-identity-bound");

    ControlResponseEnvelope raw = await host.Client.QueryAsync(
        "project-status-aggregator",
        "GetSnapshot",
        new QueryRequest("BOOTSTRAP", new PageRequest(null, 100, "identity", null)),
        CancellationToken.None);
    Assert(raw.Payload.GetProperty("status").GetString() == "READY", "real-control-status-query");
    Assert(raw.Payload.GetProperty("frontiers").EnumerateObject().Count() == 8, "independent-status-frontiers-returned");
    Assert(!raw.Payload.TryGetProperty("current_month", out _), "wire-snapshot-has-no-current-month");

    var facade = new ControlPlaneFacade(host.Client);
    PageProjection overview = await facade.QueryPageAsync("project-status-aggregator", "GetSnapshot", "BOOTSTRAP", CancellationToken.None);
    Assert(overview.LoadState == "READY", "typed-page-projection-ready");
    Assert(overview.Frontiers.Count == 8, "typed-frontiers-not-merged");
    Assert(overview.Clocks.Count == 8, "typed-clocks-not-merged");
    Assert(overview.Lanes.Count == 10 && overview.Lanes.Select(item => item.Kind).Distinct().Count() == 10, "permanent-lane-ribbon-union");
    Assert(host.Client.SessionRef is { Sha256.Length: 64 }, "handshake-session-is-content-bound-typed-ref");

    int canonicalQueryCount = 0;
    foreach (PageQueryDefinition query in ControlCenterQueryMap.Union)
    {
        QuerySelection selection = query.RequiresObjectId
            ? QuerySelection.Empty with { ObjectId = $"integration:{query.SelectorKey}:fixture" }
            : QuerySelection.Empty;
        FunctionalPageProjection functional = await facade.QueryAsync(
            new QueryInvocation(
                query.ServiceId,
                query.OperationId,
                overview.SnapshotId,
                selection,
                query.SelectorKey,
                query.DeepLinkRoute),
            CancellationToken.None);
        PageProjection projection = functional.State;
        Assert(projection.SnapshotId == overview.SnapshotId, $"typed-query-snapshot-bound:{query.ServiceId}:{query.OperationId}");
        canonicalQueryCount++;
    }
    Assert(canonicalQueryCount == 81, "all-eighty-one-canonical-query-routes-exercised-through-real-host");

    PageProjection ehs = await facade.QueryPageAsync("ehs-query-service", "QueryObservations", overview.SnapshotId, CancellationToken.None);
    Assert(ehs.LoadState == "PARTIAL" && ehs.RawStatus == "DEGRADED", "ehs-unavailable-is-explicit-partial");
    PageProjection hws = await facade.QueryPageAsync("hws-read-service", "GetExecutionAdmission", overview.SnapshotId, CancellationToken.None);
    Assert(hws.LoadState == "READY", "hws-read-remains-usable-with-ehs-unavailable");
    Assert(!facade.HasCommandSigningContext, "unassigned-command-signing-context-fails-closed");

    ElbaWorld.ControlCenter.IntegrationTests.ControlPlaneIntegrationTests.Run(Assert, routes);
    await ElbaWorld.ControlCenter.IntegrationTests.CommandSignatureIntegrationTests.Run(Assert, workspace, python, sourceRoot);
    string integrationDirectory = Path.GetDirectoryName(typeof(ElbaWorld.ControlCenter.IntegrationTests.CommandBrokerFixture).Assembly.Location)!;
    string brokerExecutable = Path.Combine(integrationDirectory, "ElbaWorld.ControlCenter.IntegrationTests.exe");
    Assert(File.Exists(brokerExecutable), "external-command-broker-fixture-apphost-available");
    string brokerHash = Sha256File(brokerExecutable);
    var broker = new ExternalCommandDraftProvider(brokerExecutable, brokerHash);
    TypedRef brokerRef = TypedRef.Object("urn:elba:test:broker:subject", "1", new string('a', 64));
    JsonElement brokerParameters = JsonSerializer.SerializeToElement(new { admission = new
    {
        execution_authority_ref = brokerRef, controller_runtime_ref = brokerRef, simulation_qualification_ref = brokerRef,
        branch_ref = brokerRef, run_profile_ref = brokerRef, input_checkpoint_ref = brokerRef,
    } }, new JsonSerializerOptions(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    });
    var brokerRequest = new CommandPreparationRequest(
        "world_execution.preflight", "ACTUAL", "broker-snapshot", 0, brokerRef, brokerRef, brokerRef, brokerRef, [brokerRef],
        brokerRef, brokerRef, [brokerRef], [brokerRef], brokerParameters, CanonicalJson.Sha256(brokerParameters),
        "urn:elba:control-intent:successor-tranche-admission:v1", true, null);
    PreparedCommand brokerCommand = await broker.PrepareAsync(brokerRequest, CancellationToken.None);
    Assert(brokerCommand.Envelope.CommandType == brokerRequest.CommandType && brokerCommand.Envelope.ExpectedSnapshotId == brokerRequest.ExpectedSnapshotId
        && brokerCommand.Envelope.ParametersSha256 == brokerRequest.ParametersSha256 && brokerCommand.Envelope.BranchRef == brokerRequest.BranchRef,
        "explicit-hash-pinned-production-broker-returns-exact-envelope");
    bool brokerDriftRejected = false;
    try { _ = new ExternalCommandDraftProvider(brokerExecutable, new string('0', 64)); }
    catch (ProtocolException exception) { brokerDriftRejected = exception.ReasonKey == "COMMAND_BROKER_EXECUTABLE_DRIFTED"; }
    Assert(brokerDriftRejected, "external-command-broker-hash-drift-fails-closed");

    string lifecycleScratch = Path.Combine(Path.GetTempPath(), "elba-world", "wp16-control-lifecycle", Guid.NewGuid().ToString("N"));
    await ElbaWorld.ControlCenter.IntegrationTests.LifecycleIntegrationTests.Run(Assert, options with { ScratchRoot = lifecycleScratch });

    string invalidPackage = Path.Combine(scratch, "invalid-package");
    Directory.CreateDirectory(Path.Combine(invalidPackage, "control"));
    await File.WriteAllTextAsync(
        Path.Combine(invalidPackage, "control", "control-runtime-binding.json"),
        "{\"schema_version\":\"1.0.0\"}");
    IControlPlaneFacade invalidBinding = ControlPlaneBootstrap.CreateFromBindingDirectory(invalidPackage);
    PageProjection invalidPage = await invalidBinding.QueryPageAsync("project-status-aggregator", "GetSnapshot", "BOOTSTRAP", CancellationToken.None);
    Assert(invalidBinding.ConnectionState == "DEGRADED" && invalidPage.LoadState == "PARTIAL", "invalid-packaged-binding-degrades-without-crash");

    string? packagedRoot = Environment.GetEnvironmentVariable("ELBA_WP16_PACKAGED_ROOT");
    if (!string.IsNullOrWhiteSpace(packagedRoot))
    {
        IControlPlaneFacade packaged = ControlPlaneBootstrap.CreateFromBindingDirectory(packagedRoot);
        PageProjection packagedPage = await packaged.QueryPageAsync("project-status-aggregator", "GetSnapshot", "BOOTSTRAP", CancellationToken.None);
        Assert(packaged.ConnectionState == "CONNECTED", "packaged-bootstrap-connects-real-canonical-host");
        Assert(packagedPage.LoadState == "READY" && packagedPage.Frontiers.Count == 8, "packaged-bootstrap-query-and-capabilities-work");
        Assert(!packaged.HasCommandSigningContext, "packaged-bootstrap-does-not-infer-signing-authority");
    }
    else
    {
        Console.WriteLine("INFO: packaged-bootstrap-smoke deferred until candidate build supplies ELBA_WP16_PACKAGED_ROOT");
    }
    Console.WriteLine("INTEGRATION TEST HARNESS PASSED");
}
catch (Exception exception)
{
    Console.Error.WriteLine($"INTEGRATION TEST HARNESS FAILED: {exception}");
    Environment.ExitCode = 1;
}
finally
{
    try
    {
        if (Directory.Exists(scratch)) Directory.Delete(scratch, recursive: true);
    }
    catch (IOException exception)
    {
        Console.Error.WriteLine($"Deferred isolated scratch cleanup: {exception.Message}");
    }
}
