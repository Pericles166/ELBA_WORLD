using System.Collections.Concurrent;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Navigation;
using ElbaWorld.ControlCenter.Services.Presentation;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.Shell;
using ElbaWorld.ControlCenter.ViewModels;

namespace ElbaWorld.ControlCenter.UnitTests;

public static class FunctionalGuiWorkflowTests
{
    private static readonly JsonSerializerOptions WireOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
    public static async Task Run(Action<bool, string> assert)
    {
        await VerifyTwelvePageQueryWorkflowsAsync(assert);
        await VerifySelectorAndDeepLinkBindingAsync(assert);
        await VerifySectionIsolationAsync(assert);
        await VerifyPersistentShellStateAsync(assert);
    }

    private static async Task VerifyTwelvePageQueryWorkflowsAsync(Action<bool, string> assert)
    {
        var facade = new TypedQueryFacade();
        IReadOnlyList<NavigationItem> navigation = NavigationRegistry.Create(facade);
        await WaitUntilAsync(() => navigation.All(item => item.Page.LoadState == "READY"));
        assert(navigation.Count == 12, "functional-harness-instantiates-twelve-real-pages");
        assert(facade.Invocations.Select(item => (item.ServiceId, item.OperationId)).Distinct().Count() >= 12,
            "twelve-pages-issue-real-facade-queries");
        assert(ControlCenterQueryMap.Union.Count == 81, "exact-eighty-one-query-route-catalog");

        foreach (NavigationItem item in navigation)
        {
            await item.Page.LoadRequiredWorkflowsAsync(CancellationToken.None);
            assert(item.Page.QuerySections.Count == item.Page.AvailableQueries.Count,
                $"{item.Page.Title}-all-functional-sections-accounted");
            assert(item.Page.QueryGroups.Count > 0 && item.Page.Items.Count > 0,
                $"{item.Page.Title}-typed-functional-groups-populated");
            assert(item.Page.Items.All(model => model.Fields.Count > 0 && model.CanonicalJson != model.Summary),
                $"{item.Page.Title}-presentation-is-structured-not-raw-json");
        }
        assert(facade.Invocations.All(item => item.Selection.Limit is >= 1 and <= 500),
            "all-page-queries-carry-explicit-bounded-page-selection");
    }

    private static async Task VerifySelectorAndDeepLinkBindingAsync(Action<bool, string> assert)
    {
        var facade = new TypedQueryFacade();
        var vm = new EntityExplorerViewModel(facade);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        string digest = new('a', 64);
        var navigation = new NavigationService();
        DeepLink unresolved = navigation.Resolve(
            $"elba://entity/entity%3Aqing?sha256={digest}&selector=full&filter=status%3AACTIVE&cursor=c-17&limit=17&sort=valid_time&region=asia");
        int before = facade.Invocations.Count;
        await vm.ApplyDeepLinkAsync(unresolved, CancellationToken.None);
        assert(vm.RevisionChooserVisible && facade.Invocations.Count == before,
            "missing-revision-opens-chooser-without-ambiguous-detail-query");
        assert(vm.CurrentDeepLink.Contains("sha256=", StringComparison.Ordinal)
            && vm.CurrentDeepLink.Contains("selector=full", StringComparison.Ordinal)
            && vm.CurrentDeepLink.Contains("region=asia", StringComparison.Ordinal),
            "deep-link-preserves-hash-selector-and-route-parameters");

        DeepLink resolved = navigation.Resolve(
            $"elba://entity/entity%3Aqing?revision=r-9&sha256={digest}&selector=full&filter=status%3AACTIVE&cursor=c-17&limit=17&sort=valid_time&region=asia");
        await vm.ApplyDeepLinkAsync(resolved, CancellationToken.None);
        QueryInvocation invocation = facade.Invocations.Last(item => item.OperationId == "GetEntity");
        assert(invocation.SelectorKey == "entity_id"
            && invocation.Selection.ObjectId == "entity:qing"
            && invocation.Selection.RevisionId == "r-9"
            && invocation.Selection.Sha256 == digest
            && invocation.Selection.Selector == "full"
            && invocation.Selection.Filter == "status:ACTIVE"
            && invocation.Selection.Cursor == "c-17"
            && invocation.Selection.Limit == 17
            && invocation.Selection.Sort == "valid_time"
            && invocation.Selection.Parameters.GetValueOrDefault("region") == "asia",
            "detail-query-transmits-exact-id-revision-hash-filter-and-selectors");
        var item = vm.QuerySections.Single(section => section.OperationId == "GetEntity").Items.Single();
        vm.OpenStructuredItemCommand.Execute(item);
        assert(vm.SelectedStructuredItem == item
            && vm.DetailWorkbenches.Any(workbench => workbench.BoundIdentity == item.Identity && workbench.Fields.Count > 0),
            "real-detail-workbench-binds-selected-typed-object-and-fields");
    }

    private static async Task VerifySectionIsolationAsync(Action<bool, string> assert)
    {
        var facade = new TypedQueryFacade { FailOperation = "QueryCoverage" };
        var vm = new WorldExplorerViewModel(facade);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        await vm.LoadRequiredWorkflowsAsync(CancellationToken.None);
        QuerySectionProjection failed = vm.QuerySections.Single(item => item.OperationId == "QueryCoverage");
        assert(failed.LoadState == "ERROR" && failed.Issues.Count == 1,
            "section-failure-is-explicit-and-localized");
        assert(vm.QuerySections.Any(item => item.OperationId == "QueryRegions" && item.LoadState == "READY" && item.Items.Count > 0),
            "section-failure-does-not-erase-independent-world-data");
        assert(vm.QueryWorkflowStatus.StartsWith("REQUIRED_WORKFLOWS_SECTION_ERRORS:", StringComparison.Ordinal),
            "page-reports-partial-workflow-without-false-ready");
    }

    private static async Task VerifyPersistentShellStateAsync(Action<bool, string> assert)
    {
        var facade = new TypedQueryFacade();
        await using var shell = new ShellViewModel(facade);
        await WaitUntilAsync(() => shell.PersistentLoadState == "READY");
        string snapshot = shell.PersistentSnapshotId;
        string[] lanes = shell.PersistentLanes.Select(item => item.Kind).ToArray();
        string[] clocks = shell.PersistentClocks.Select(item => item.Kind).ToArray();
        assert(lanes.Length == 10 && clocks.Length == 8,
            "shell-maintains-ten-lanes-and-eight-independent-clocks");

        ResearchClaimsViewModel ehs = (ResearchClaimsViewModel)shell.Navigation.Single(item => item.Page is ResearchClaimsViewModel).Page;
        facade.FailOperation = "QueryQuestions";
        await ehs.RefreshPageAsync(CancellationToken.None);
        assert(ehs.LoadState == "ERROR" && shell.PersistentSnapshotId == snapshot
            && shell.PersistentLanes.Select(item => item.Kind).SequenceEqual(lanes)
            && shell.PersistentClocks.Select(item => item.Kind).SequenceEqual(clocks),
            "ehs-page-degradation-cannot-contaminate-persistent-project-status");
    }

    private static async Task WaitUntilAsync(Func<bool> predicate)
    {
        for (int attempt = 0; attempt < 200 && !predicate(); attempt++) await Task.Delay(10);
        if (!predicate()) throw new TimeoutException("Functional GUI workflow did not settle.");
    }

    private sealed class TypedQueryFacade : IControlPlaneFacade
    {
        private static readonly string[] LaneKinds =
        [
            "FOUNDATIONAL_CANON", "EXECUTION_ACTUAL", "CANON", "EHS_RESEARCH", "TRANCHE_REVIEW",
            "ENSEMBLE", "COUNTERFACTUAL", "BENCHMARK", "DIAGNOSTIC", "INTERVENTION_PROPOSAL",
        ];
        private static readonly string[] ClockKinds =
        [
            "OCCURRENCE_WORLD_VALID", "ACTOR_KNOWLEDGE", "RECORD_CREATION_REVISION", "ARCHIVE_ACCESS",
            "EHS_ACQUISITION", "INTERPRETATION_REVIEW", "PUBLICATION", "SYSTEM_TRANSACTION_SUPERSESSION",
        ];
        public ConcurrentQueue<QueryInvocation> Invocations { get; } = new();
        public string? FailOperation { get; set; }
        public string ConnectionState => "CONNECTED";
        public bool HasCommandSigningContext => false;
        public TypedRef? SessionRef => null;
        public event EventHandler? ConnectionStateChanged { add { } remove { } }

        public Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken) =>
            Task.FromResult(State(serviceId, operationId));

        public Task<FunctionalPageProjection> QueryAsync(QueryInvocation invocation, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            Invocations.Enqueue(invocation);
            if (invocation.OperationId == FailOperation) throw new ProtocolException("DETERMINISTIC_SECTION_FAILURE");
            PageProjection state = State(invocation.ServiceId, invocation.OperationId);
            string identity = invocation.Selection.ObjectId ?? $"urn:elba:{invocation.ServiceId}:{invocation.OperationId}";
            string revision = invocation.Selection.RevisionId ?? "r-1";
            char digestDigit = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes(invocation.OperationId)))[0];
            string digest = invocation.Selection.Sha256 ?? new string(digestDigit, 64);
            JsonElement value = JsonSerializer.SerializeToElement(new
            {
                object_id = identity,
                revision_id = revision,
                sha256 = digest,
                object_kind = invocation.OperationId,
                status = "ACTIVE",
                summary = $"Typed {invocation.OperationId} fixture",
                valid_time = "1891-01-01",
                provenance_ref = Ref("source"),
            }, WireOptions);
            return Task.FromResult(StructuredProjectionFactory.FromElements(state, invocation, [value]));
        }

        private static PageProjection State(string service, string operation)
        {
            TypedRef source = Ref($"{service}:{operation}");
            return new(
                "snapshot-functional-1",
                DateTimeOffset.Parse("1891-01-01T00:00:00Z"),
                "READY",
                false,
                [],
                LaneKinds.Select(kind => new LaneProjection(kind, $"{kind}:BOUND", "CURRENT", "EXACT", source, source, null, "1891-01-01T00:00:00Z")).ToArray(),
                ClockKinds.Select(kind => new HistoricalClockProjection(kind, "1891-01-01", "DAY", "CURRENT", source, source, null)).ToArray(),
                LaneKinds.Select(kind => new StatusFrontierProjection(kind, $"{kind}:BOUND", "CURRENT", source, [source], "1891-01-01T00:00:00Z", null)).ToArray(),
                [], [], [], [source], [], [], "VERIFIED", "READY");
        }

        public Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken) =>
            throw new ProtocolException("CAPTURE_AND_QUERY_FACADE_IS_READ_ONLY");
        public Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken) =>
            throw new ProtocolException("CAPTURE_AND_QUERY_FACADE_IS_READ_ONLY");
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;

        private static TypedRef Ref(string id)
        {
            string digest = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(id)));
            return TypedRef.Object($"urn:elba:test:{Uri.EscapeDataString(id)}", "r-1", digest);
        }
    }
}
