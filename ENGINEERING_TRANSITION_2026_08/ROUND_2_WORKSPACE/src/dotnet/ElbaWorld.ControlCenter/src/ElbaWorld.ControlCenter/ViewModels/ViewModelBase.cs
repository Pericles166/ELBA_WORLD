using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Runtime.CompilerServices;
using System.Text.Json;
using System.Windows.Input;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Navigation;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.ViewModels.Dialogs;

namespace ElbaWorld.ControlCenter.ViewModels;

public abstract class ViewModelBase : INotifyPropertyChanged
{
    public event PropertyChangedEventHandler? PropertyChanged;
    protected bool Set<T>(ref T field, T value, [CallerMemberName] string? name = null)
    {
        if (EqualityComparer<T>.Default.Equals(field, value)) return false;
        field = value;
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
        return true;
    }
    protected void Raise([CallerMemberName] string? name = null) => PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
}

public sealed class AsyncRelayCommand(Func<CancellationToken, Task> execute, Func<bool>? canExecute = null) : ICommand
{
    private CancellationTokenSource? _cancellation;
    private bool _running;
    public event EventHandler? CanExecuteChanged;
    public bool CanExecute(object? parameter) => !_running && (canExecute?.Invoke() ?? true);
    public async void Execute(object? parameter)
    {
        if (!CanExecute(parameter)) return;
        _running = true;
        _cancellation = new CancellationTokenSource();
        RaiseCanExecuteChanged();
        try { await execute(_cancellation.Token); }
        finally { _running = false; _cancellation.Dispose(); _cancellation = null; RaiseCanExecuteChanged(); }
    }
    public void Cancel() => _cancellation?.Cancel();
    public void RaiseCanExecuteChanged() => CanExecuteChanged?.Invoke(this, EventArgs.Empty);
}

public sealed class PresentationCommand(Action<object?> execute, Predicate<object?>? canExecute = null) : ICommand
{
    public event EventHandler? CanExecuteChanged;
    public bool CanExecute(object? parameter) => canExecute?.Invoke(parameter) ?? true;
    public void Execute(object? parameter) => execute(parameter);
    public void RaiseCanExecuteChanged() => CanExecuteChanged?.Invoke(this, EventArgs.Empty);
}

public abstract class PageViewModelBase : ViewModelBase
{
    private static readonly HashSet<string> ZeroWriteValidationCommands =
    [
        "world_execution.preflight", "legacy_run_package.validate", "legacy_tranche_package.validate", "canon_delivery.validate",
        "evidence_admission.validate", "activity_plan.validate", "citation.validate_binding", "review_assignment.evaluate",
        "revision.validate", "dependency_impact.preview", "governance_package.validate",
    ];
    private readonly IControlPlaneFacade _facade;
    private string _loadState = "IDLE";
    private string _snapshotId = "BOOTSTRAP";
    private DateTimeOffset _snapshotAsOf;
    private bool _isStale;
    private bool _isBusy;
    private string _integritySummary = "NOT_EVALUATED";
    private string _rawStatus = "UNKNOWN";
    private string? _selectedCommandType;
    private string _lastCommandResult = "No command submitted.";
    private string _lastCommandAuthority = "NO AUTHORITY INFERRED";
    private string _lastCommandReceipt = "NO COMMAND RECEIPT";
    private PreparedCommand? _pendingMutation;
    private CommandPreparationRequest? _pendingPreparation;
    private JsonElement? _pendingAuthoritativeWritePlan;
    private string? _pendingAuthoritativeWritePlanHash;
    private TypedRef? _pendingValidationReceiptRef;
    private string? _pendingCommitCommandType;
    private JsonElement? _pendingCommitParameters;
    private string _lastAuthoritativeWritePlan = "NO AUTHORITATIVE SERVER WRITE PLAN";
    private string _lastAuthoritativeWritePlanHash = "NO AUTHORITATIVE SERVER WRITE PLAN HASH";
    private string _lastValidationReceipt = "NO VALIDATION RECEIPT";
    private bool _confirmationAcknowledged;
    private string _lastNavigationResult = "No navigation requested.";
    private string _commandExpectedRevision = "0";
    private string _commandBranchRefJson = string.Empty;
    private string _commandRealizationRefJson = string.Empty;
    private string _commandQualificationRefsJson = "[]";
    private string _commandInputRefsJson = "[]";
    private string _commandParametersJson = "{}";
    private string _commandIntentSchemaId = "NO_COMMAND_SELECTED";
    private PageQueryDefinition? _selectedQuery;
    private string _queryWorkflowStatus = "NOT_LOADED";
    private string _queryObjectId = string.Empty;
    private string _queryRevisionId = string.Empty;
    private string _querySha256 = string.Empty;
    private string _querySelector = string.Empty;
    private string _queryFilter = string.Empty;
    private string _queryParameters = string.Empty;
    private string _queryCursor = string.Empty;
    private string _queryLimit = "100";
    private string _querySort = "identity";
    private bool _revisionChooserVisible;
    private DeepLink? _pendingDeepLink;
    private DeepLink? _activeDeepLink;
    private StructuredItemProjection? _selectedStructuredItem;

    protected PageViewModelBase(
        IControlPlaneFacade facade,
        string title,
        string serviceId,
        string operationId,
        IEnumerable<string> commandTypes,
        string deepLinkRoute,
        string domainSummary,
        IEnumerable<string> domainSections)
    {
        _facade = facade;
        Title = title;
        ServiceId = serviceId;
        OperationId = operationId;
        DeepLinkRoute = deepLinkRoute;
        DomainSummary = domainSummary;
        DomainSections = new ObservableCollection<string>(domainSections);
        AvailableQueries = new ObservableCollection<PageQueryDefinition>(ControlCenterQueryMap.ForPage(title));
        _selectedQuery = AvailableQueries.FirstOrDefault(item => item.ServiceId == serviceId && item.OperationId == operationId) ?? AvailableQueries[0];
        DetailWorkbenches = new ObservableCollection<DialogViewModelBase>(DetailWorkbenchRegistry.ForPage(title));
        AvailableCommands = new ObservableCollection<string>(commandTypes);
        RefreshCommand = new AsyncRelayCommand(RefreshPageAsync);
        RunSelectedQueryCommand = new AsyncRelayCommand(RunSelectedQueryAsync, () => SelectedQuery is not null && !IsBusy);
        LoadRequiredWorkflowsCommand = new AsyncRelayCommand(LoadRequiredWorkflowsAsync, () => !IsBusy);
        ResolveRevisionCommand = new AsyncRelayCommand(ResolveRevisionAsync, () => RevisionChooserVisible && !string.IsNullOrWhiteSpace(QueryRevisionId));
        OpenStructuredItemCommand = new PresentationCommand(OpenStructuredItem, value => value is StructuredItemProjection);
        SubmitDryRunCommand = new AsyncRelayCommand(SubmitDryRunAsync, CanSubmitDryRun);
        ConfirmCommitCommand = new AsyncRelayCommand(ConfirmAndCommitAsync, CanConfirmCommit);
        CopyDeepLinkCommand = new AsyncRelayCommand(CopyCurrentDeepLinkAsync);
        OpenEvidenceCommand = new AsyncRelayCommand(OpenEvidenceAsync);
        SelectedCommandType = AvailableCommands.FirstOrDefault();
        _ = RefreshPageAsync(CancellationToken.None);
    }

    public string Title { get; }
    public string ServiceId { get; }
    public string OperationId { get; }
    public string DeepLinkRoute { get; }
    public string DomainSummary { get; }
    public ObservableCollection<string> DomainSections { get; }
    public string LoadState { get => _loadState; private set => Set(ref _loadState, value); }
    public string SnapshotId { get => _snapshotId; private set { if (Set(ref _snapshotId, value)) { ClearPendingConfirmation(); Raise(nameof(CurrentDeepLink)); Raise(nameof(EvidenceDeepLink)); Raise(nameof(CommandIntentStatus)); Raise(nameof(CommandIntentBindingHash)); } } }
    public DateTimeOffset SnapshotAsOf { get => _snapshotAsOf; private set => Set(ref _snapshotAsOf, value); }
    public string SnapshotToken => SnapshotId;
    public bool IsStale { get => _isStale; private set => Set(ref _isStale, value); }
    public bool IsBusy { get => _isBusy; private set => Set(ref _isBusy, value); }
    public string IntegritySummary { get => _integritySummary; private set => Set(ref _integritySummary, value); }
    public string RawStatus { get => _rawStatus; private set => Set(ref _rawStatus, value); }
    public ObservableCollection<string> StalenessReasons { get; } = [];
    public ObservableCollection<LaneProjection> Lanes { get; } = [];
    public ObservableCollection<HistoricalClockProjection> Clocks { get; } = [];
    public ObservableCollection<StatusFrontierProjection> StatusFrontiers { get; } = [];
    public ObservableCollection<TypedRef> SourceRefs { get; } = [];
    public ObservableCollection<PermissionProjection> PermissionDecisions { get; } = [];
    public ObservableCollection<IssueProjection> Errors { get; } = [];
    public ObservableCollection<string> PartialSections { get; } = [];
    public ObservableCollection<string> RestrictedSections { get; } = [];
    public ObservableCollection<StructuredItemProjection> Items { get; } = [];
    public ObservableCollection<PageQueryDefinition> AvailableQueries { get; }
    public ObservableCollection<QuerySectionProjection> QuerySections { get; } = [];
    public ObservableCollection<QueryGroupProjection> QueryGroups { get; } = [];
    public ObservableCollection<DialogViewModelBase> DetailWorkbenches { get; }
    public PageQueryDefinition? SelectedQuery { get => _selectedQuery; set { if (Set(ref _selectedQuery, value)) { Raise(nameof(SelectedQueryRequirement)); RunSelectedQueryCommand.RaiseCanExecuteChanged(); } } }
    public string SelectedQueryRequirement => SelectedQuery?.RequirementSummary ?? "No query selected.";
    public string QueryWorkflowStatus { get => _queryWorkflowStatus; private set => Set(ref _queryWorkflowStatus, value); }
    public string QueryObjectId { get => _queryObjectId; set { if (Set(ref _queryObjectId, value)) Raise(nameof(QueryBindingSummary)); } }
    public string QueryRevisionId { get => _queryRevisionId; set { if (Set(ref _queryRevisionId, value)) { Raise(nameof(QueryBindingSummary)); ResolveRevisionCommand.RaiseCanExecuteChanged(); } } }
    public string QuerySha256 { get => _querySha256; set { if (Set(ref _querySha256, value)) Raise(nameof(QueryBindingSummary)); } }
    public string QuerySelector { get => _querySelector; set { if (Set(ref _querySelector, value)) Raise(nameof(QueryBindingSummary)); } }
    public string QueryFilter { get => _queryFilter; set { if (Set(ref _queryFilter, value)) Raise(nameof(QueryBindingSummary)); } }
    public string QueryParameters { get => _queryParameters; set { if (Set(ref _queryParameters, value)) Raise(nameof(QueryBindingSummary)); } }
    public string QueryCursor { get => _queryCursor; set => Set(ref _queryCursor, value); }
    public string QueryLimit { get => _queryLimit; set => Set(ref _queryLimit, value); }
    public string QuerySort { get => _querySort; set => Set(ref _querySort, value); }
    public string QueryBindingSummary => BuildSelection(out QuerySelection? selection, out string reason)
        ? selection!.AccessibleSummary : reason;
    public bool RevisionChooserVisible { get => _revisionChooserVisible; private set => Set(ref _revisionChooserVisible, value); }
    public StructuredItemProjection? SelectedStructuredItem { get => _selectedStructuredItem; set => Set(ref _selectedStructuredItem, value); }
    public ObservableCollection<string> AvailableCommands { get; }
    public string? SelectedCommandType { get => _selectedCommandType; set { if (Set(ref _selectedCommandType, value)) { ApplyIntentDescriptor(); ClearPendingConfirmation(); Raise(nameof(SelectedCommandMode)); Raise(nameof(SelectedTargetLane)); Raise(nameof(SelectedPermissionSummary)); SubmitDryRunCommand.RaiseCanExecuteChanged(); } } }
    public string SelectedCommandMode => SelectedCommandType is not null && ZeroWriteValidationCommands.Contains(SelectedCommandType) ? "ZERO_WRITE_VALIDATION" : "MUTATION_OR_EXPORT_REQUIRES_EXPLICIT_CONFIRMATION";
    public string SelectedTargetLane => TargetLaneFor(SelectedCommandType);
    private static string TargetLaneFor(string? commandType) => commandType switch
    {
        null => "NO_TARGET",
        var value when value.StartsWith("world_execution.", StringComparison.Ordinal) || value.StartsWith("legacy_", StringComparison.Ordinal) => "ACTUAL",
        var value when value.StartsWith("canon_delivery.", StringComparison.Ordinal) => "CANON",
        var value when value.StartsWith("governance_", StringComparison.Ordinal) || value.StartsWith("authority_", StringComparison.Ordinal) => "GOVERNANCE",
        var value when value.Contains("proposal", StringComparison.Ordinal) => "INTERVENTION",
        var value when value.StartsWith("status_", StringComparison.Ordinal) || value.EndsWith(".export", StringComparison.Ordinal) => "DIAGNOSTIC",
        _ => "EHS",
    };
    public string SelectedPermissionSummary => PermissionDecisions.FirstOrDefault(item => item.CommandType == SelectedCommandType)?.AccessibleName ?? "No content-bound permission decision";
    public string LastCommandResult { get => _lastCommandResult; private set => Set(ref _lastCommandResult, value); }
    public string LastCommandAuthority { get => _lastCommandAuthority; private set => Set(ref _lastCommandAuthority, value); }
    public string LastCommandReceipt { get => _lastCommandReceipt; private set => Set(ref _lastCommandReceipt, value); }
    public string LastAuthoritativeWritePlan { get => _lastAuthoritativeWritePlan; private set => Set(ref _lastAuthoritativeWritePlan, value); }
    public string LastAuthoritativeWritePlanHash { get => _lastAuthoritativeWritePlanHash; private set => Set(ref _lastAuthoritativeWritePlanHash, value); }
    public string LastValidationReceipt { get => _lastValidationReceipt; private set => Set(ref _lastValidationReceipt, value); }
    public string CommandExpectedRevision { get => _commandExpectedRevision; set { if (Set(ref _commandExpectedRevision, value)) IntentChanged(); } }
    public string CommandBranchRefJson { get => _commandBranchRefJson; set { if (Set(ref _commandBranchRefJson, value)) IntentChanged(); } }
    public string CommandRealizationRefJson { get => _commandRealizationRefJson; set { if (Set(ref _commandRealizationRefJson, value)) IntentChanged(); } }
    public string CommandQualificationRefsJson { get => _commandQualificationRefsJson; set { if (Set(ref _commandQualificationRefsJson, value)) IntentChanged(); } }
    public string CommandInputRefsJson { get => _commandInputRefsJson; set { if (Set(ref _commandInputRefsJson, value)) IntentChanged(); } }
    public string CommandParametersJson { get => _commandParametersJson; set { if (Set(ref _commandParametersJson, value)) IntentChanged(); } }
    public string CommandIntentSchemaId { get => _commandIntentSchemaId; private set => Set(ref _commandIntentSchemaId, value); }
    public string CommandIntentStatus
    {
        get
        {
            PermissionProjection? permission = SelectedPermission;
            if (permission is null) return "CONTENT_BOUND_PERMISSION_REQUIRED";
            return TryCreatePreparation(permission, true, null, out _, out string reason)
                ? "CONTENT_BOUND_INTENT_READY" : reason;
        }
    }
    public string CommandIntentBindingHash
    {
        get
        {
            PermissionProjection? permission = SelectedPermission;
            return permission is not null && TryCreatePreparation(permission, true, null, out CommandPreparationRequest? request, out _)
                ? IntentBindingHash(request!)
                : "INTENT_NOT_BOUND";
        }
    }
    public string PendingWritePlanHash => _pendingAuthoritativeWritePlanHash ?? "NO PENDING WRITE PLAN";
    public string PendingCommandType => _pendingCommitCommandType ?? SelectedCommandType ?? "NO PENDING COMMAND";
    public string PendingWritePlan => _pendingAuthoritativeWritePlan is { } plan
        ? System.Text.Encoding.UTF8.GetString(CanonicalJson.Serialize(plan)) : "NO PENDING WRITE PLAN";
    public string PendingValidationReceipt => _pendingValidationReceiptRef is { } receipt
        ? RefSummary(receipt) : "NO PENDING VALIDATION RECEIPT";
    public string PendingTarget => _pendingPreparation is null ? "NO PENDING TARGET" : RefSummary(_pendingPreparation.TargetSubjectRef);
    public string PendingIntentBindingHash => _pendingPreparation is null ? "NO PENDING INTENT" : IntentBindingHash(_pendingPreparation);
    public string PendingBranchRef => _pendingPreparation is null ? "NO PENDING BRANCH" : RefSummary(_pendingPreparation.BranchRef);
    public string PendingRealizationRef => _pendingPreparation is null ? "NO PENDING REALIZATION" : RefSummary(_pendingPreparation.RealizationRef);
    public string PendingParametersSha256 => _pendingCommitParameters is { } commitParameters
        ? CanonicalJson.Sha256(commitParameters)
        : _pendingPreparation?.ParametersSha256 ?? "NO PENDING PARAMETERS";
    public string PendingInputRefs => _pendingPreparation is null ? "NO PENDING INPUTS" : string.Join(';',
        _pendingPreparation.InputRefs.Concat(_pendingValidationReceiptRef is TypedRef receipt ? [receipt] : []).Select(RefSummary));
    public string PendingRollbackSemantics => _pendingAuthoritativeWritePlan is { } plan
        ? PlanField(plan, "rollback_semantics") ?? "NOT_DECLARED_BY_SERVER_WRITE_PLAN"
        : "NO PENDING ROLLBACK SEMANTICS";
    public bool HasPendingConfirmation => _pendingMutation is not null
        && _pendingAuthoritativeWritePlan is not null
        && _pendingAuthoritativeWritePlanHash is not null
        && _pendingValidationReceiptRef is not null;
    public bool ConfirmationAcknowledged
    {
        get => _confirmationAcknowledged;
        set
        {
            if (Set(ref _confirmationAcknowledged, value)) ConfirmCommitCommand.RaiseCanExecuteChanged();
        }
    }
    public string LastNavigationResult { get => _lastNavigationResult; private set => Set(ref _lastNavigationResult, value); }
    public string CurrentDeepLink => BuildCurrentDeepLink();
    public string EvidenceDeepLink => $"elba://provenance/{Uri.EscapeDataString(ServiceId)}?operation={Uri.EscapeDataString(OperationId)}&snapshot={Uri.EscapeDataString(SnapshotId)}";
    public AsyncRelayCommand RefreshCommand { get; }
    public AsyncRelayCommand RunSelectedQueryCommand { get; }
    public AsyncRelayCommand LoadRequiredWorkflowsCommand { get; }
    public AsyncRelayCommand ResolveRevisionCommand { get; }
    public PresentationCommand OpenStructuredItemCommand { get; }
    public AsyncRelayCommand SubmitDryRunCommand { get; }
    public AsyncRelayCommand ConfirmCommitCommand { get; }
    public AsyncRelayCommand CopyDeepLinkCommand { get; }
    public AsyncRelayCommand OpenEvidenceCommand { get; }
    public IReadOnlyList<string> CancellableOperations => IsBusy ? ["Refresh"] : [];

    public async Task CopyCurrentDeepLinkAsync(CancellationToken cancellationToken)
    {
        LastNavigationResult = await InAppNavigationSession.Shared.CopyAsync(CurrentDeepLink, cancellationToken);
    }

    public async Task OpenEvidenceAsync(CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        DeepLink target = InAppNavigationSession.Shared.Navigate(EvidenceDeepLink);
        LastNavigationResult = target.RequiresRevisionSelection
            ? $"REVISION_CHOOSER_REQUIRED:{target.Route}:{target.ObjectId}"
            : $"NAVIGATED_IN_APP:{target.Route}:{target.ObjectId}";
        // Keep command completion asynchronous so UI command state and screen
        // selection are observed in a deterministic dispatcher turn.
        await Task.Yield();
        cancellationToken.ThrowIfCancellationRequested();
    }

    public async Task RefreshPageAsync(CancellationToken cancellationToken)
    {
        ClearPendingConfirmation();
        IsBusy = true;
        LoadState = "LOADING";
        try
        {
            PageQueryDefinition primary = new(ServiceId, OperationId);
            FunctionalPageProjection result = await _facade.QueryAsync(
                BuildInvocation(primary, QuerySelection.Empty), cancellationToken);
            PageProjection page = result.State;
            SnapshotId = page.SnapshotId;
            SnapshotAsOf = page.SnapshotAsOf;
            LoadState = page.LoadState;
            IsStale = page.IsStale;
            IntegritySummary = page.IntegritySummary;
            RawStatus = page.RawStatus;
            Replace(StalenessReasons, page.StalenessReasons);
            Replace(Lanes, page.Lanes);
            Replace(Clocks, page.Clocks);
            Replace(StatusFrontiers, page.Frontiers);
            Replace(SourceRefs, page.SourceRefs);
            Replace(PermissionDecisions, page.Permissions);
            Raise(nameof(SelectedPermissionSummary));
            Raise(nameof(CommandIntentStatus));
            Raise(nameof(CommandIntentBindingHash));
            Replace(Errors, page.Issues);
            Replace(Items, result.Items);
            Replace(PartialSections, page.PartialSections);
            Replace(RestrictedSections, page.RestrictedSections);
            UpsertQuerySection(primary, result);
            SubmitDryRunCommand.RaiseCanExecuteChanged();
            ConfirmCommitCommand.RaiseCanExecuteChanged();
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            LoadState = "ERROR";
            string diagnosticReason = exception is Services.Transport.ProtocolException protocol ? protocol.ReasonKey : exception.GetType().Name;
            Errors.Add(new("EW-GUI-500-QUERY_FAILED", "QUERY_FAILED", "The query failed; previously readable content was retained.", "ERROR", diagnosticReason));
        }
        finally { IsBusy = false; }
    }

    public async Task RunSelectedQueryAsync(CancellationToken cancellationToken)
    {
        PageQueryDefinition? selected = SelectedQuery;
        if (selected is null) return;
        if (!BuildSelection(out QuerySelection? selection, out string validationReason))
        {
            QueryWorkflowStatus = validationReason;
            return;
        }
        if (selected.RequiresObjectId && string.IsNullOrWhiteSpace(selection!.ObjectId))
        {
            UpsertSelectionRequired(selected, "OBJECT_ID_REQUIRED");
            QueryWorkflowStatus = "SELECTION_REQUIRED:OBJECT_ID";
            return;
        }
        IsBusy = true;
        QueryWorkflowStatus = "LOADING_SELECTED_QUERY";
        try
        {
            FunctionalPageProjection result = await _facade.QueryAsync(BuildInvocation(selected, selection!), cancellationToken);
            PageProjection page = result.State;
            if (page.SnapshotId != SnapshotId) throw new ProtocolException("QUERY_SNAPSHOT_MISMATCH");
            UpsertQuerySection(selected, result);
            QueryWorkflowStatus = page.LoadState is "READY" or "EMPTY" ? "SELECTED_QUERY_READY" : $"SELECTED_QUERY_{page.LoadState}";
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            QueryWorkflowStatus = $"SELECTED_QUERY_FAILED:{StableReason(exception)}";
        }
        finally { IsBusy = false; RunSelectedQueryCommand.RaiseCanExecuteChanged(); LoadRequiredWorkflowsCommand.RaiseCanExecuteChanged(); }
    }

    public async Task LoadRequiredWorkflowsAsync(CancellationToken cancellationToken)
    {
        IsBusy = true;
        QueryWorkflowStatus = "LOADING_REQUIRED_WORKFLOWS";
        int failures = 0;
        int partial = 0;
        string snapshot = SnapshotId;
        try
        {
            foreach (PageQueryDefinition query in AvailableQueries)
            {
                cancellationToken.ThrowIfCancellationRequested();
                if (query.RequiresObjectId)
                {
                    UpsertSelectionRequired(query, "SELECT_AN_OBJECT_TO_LOAD_DETAIL");
                    continue;
                }
                try
                {
                    FunctionalPageProjection result = await _facade.QueryAsync(
                        BuildInvocation(query, QuerySelection.Empty), cancellationToken);
                    PageProjection page = result.State;
                    if (page.SnapshotId != snapshot) throw new ProtocolException("QUERY_SNAPSHOT_MISMATCH");
                    UpsertQuerySection(query, result);
                    if (page.LoadState is "PARTIAL" or "STALE" or "RESTRICTED") partial++;
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    failures++;
                    UpsertFailedSection(query, StableReason(exception));
                }
            }
            QueryWorkflowStatus = failures > 0
                ? $"REQUIRED_WORKFLOWS_SECTION_ERRORS:{failures}"
                : partial > 0 ? $"REQUIRED_WORKFLOWS_PARTIAL:{partial}" : "REQUIRED_WORKFLOWS_READY";
        }
        finally
        {
            IsBusy = false;
            RunSelectedQueryCommand.RaiseCanExecuteChanged();
            LoadRequiredWorkflowsCommand.RaiseCanExecuteChanged();
        }
    }

    public async Task ApplyDeepLinkAsync(DeepLink link, CancellationToken cancellationToken)
    {
        PageQueryDefinition? query = ControlCenterQueryMap.ForDeepLinkRoute(link.Route);
        if (query is null || !AvailableQueries.Any(item => item.ServiceId == query.ServiceId && item.OperationId == query.OperationId))
        {
            QueryWorkflowStatus = $"DEEP_LINK_ROUTE_NOT_AVAILABLE_ON_PAGE:{link.Route}";
            return;
        }
        _activeDeepLink = link;
        SelectedQuery = AvailableQueries.First(item => item.ServiceId == query.ServiceId && item.OperationId == query.OperationId);
        QueryObjectId = link.ObjectId == link.Route ? string.Empty : link.ObjectId;
        QueryRevisionId = link.Revision ?? string.Empty;
        QuerySha256 = link.Query.GetValueOrDefault("sha256") ?? string.Empty;
        QuerySelector = link.Query.GetValueOrDefault("selector") ?? string.Empty;
        QueryFilter = link.Query.GetValueOrDefault("filter") ?? string.Empty;
        QueryCursor = link.Query.GetValueOrDefault("cursor") ?? string.Empty;
        QuerySort = link.Query.GetValueOrDefault("sort") ?? "identity";
        QueryLimit = link.Query.GetValueOrDefault("limit") ?? "100";
        QueryParameters = string.Join('&', link.Query
            .Where(item => item.Key is not ("revision" or "sha256" or "selector" or "filter" or "cursor" or "sort" or "limit" or "snapshot"))
            .OrderBy(item => item.Key, StringComparer.Ordinal)
            .Select(item => $"{Uri.EscapeDataString(item.Key)}={Uri.EscapeDataString(item.Value)}"));
        if (link.Query.TryGetValue("snapshot", out string? linkedSnapshot) && !string.IsNullOrWhiteSpace(linkedSnapshot))
            SnapshotId = linkedSnapshot;
        Raise(nameof(CurrentDeepLink));
        if (link.RequiresRevisionSelection)
        {
            _pendingDeepLink = link;
            RevisionChooserVisible = true;
            QueryWorkflowStatus = $"REVISION_CHOOSER_REQUIRED:{link.Route}:{link.ObjectId}";
            DetailWorkbenchRegistry.MarkRevisionRequired(DetailWorkbenches, link);
            return;
        }
        _pendingDeepLink = null;
        RevisionChooserVisible = false;
        await RunSelectedQueryAsync(cancellationToken);
    }

    private async Task ResolveRevisionAsync(CancellationToken cancellationToken)
    {
        DeepLink? pending = _pendingDeepLink;
        if (pending is null || string.IsNullOrWhiteSpace(QueryRevisionId)) return;
        var query = new Dictionary<string, string>(pending.Query, StringComparer.Ordinal)
        {
            ["revision"] = QueryRevisionId,
        };
        if (!string.IsNullOrWhiteSpace(QuerySha256)) query["sha256"] = QuerySha256;
        _activeDeepLink = new DeepLink(pending.Route, pending.ObjectId, QueryRevisionId, query, false);
        _pendingDeepLink = null;
        RevisionChooserVisible = false;
        Raise(nameof(CurrentDeepLink));
        await RunSelectedQueryAsync(cancellationToken);
    }

    private void OpenStructuredItem(object? value)
    {
        if (value is not StructuredItemProjection item) return;
        SelectedStructuredItem = item;
        QuerySectionProjection? section = QuerySections.FirstOrDefault(candidate =>
            candidate.ServiceId == item.ServiceId && candidate.OperationId == item.OperationId);
        if (section is not null) DetailWorkbenchRegistry.Bind(DetailWorkbenches, item, section);
        if (!string.IsNullOrWhiteSpace(item.ImmutableDeepLink))
            InAppNavigationSession.Shared.Navigate(item.ImmutableDeepLink);
    }

    private QueryInvocation BuildInvocation(PageQueryDefinition query, QuerySelection selection) =>
        new(query.ServiceId, query.OperationId, SnapshotId, selection, query.SelectorKey, query.DeepLinkRoute);

    private bool BuildSelection(out QuerySelection? selection, out string reason)
    {
        selection = null;
        reason = "QUERY_BINDING_INVALID";
        if (!int.TryParse(QueryLimit, out int limit) || limit is < 1 or > 500)
        {
            reason = "PAGE_LIMIT_INVALID";
            return false;
        }
        if (!string.IsNullOrWhiteSpace(QuerySha256) && !IsSha256(QuerySha256))
        {
            reason = "SHA256_INVALID";
            return false;
        }
        if (!TryParseParameters(QueryParameters, out IReadOnlyDictionary<string, string>? parameters, out reason)) return false;
        selection = new QuerySelection(
            NullIfWhiteSpace(QueryObjectId),
            NullIfWhiteSpace(QueryRevisionId),
            NullIfWhiteSpace(QuerySha256)?.ToLowerInvariant(),
            NullIfWhiteSpace(QuerySelector),
            NullIfWhiteSpace(QueryCursor),
            limit,
            NullIfWhiteSpace(QuerySort),
            NullIfWhiteSpace(QueryFilter),
            parameters!);
        return true;
    }

    private static bool TryParseParameters(
        string value,
        out IReadOnlyDictionary<string, string>? parameters,
        out string reason)
    {
        var parsed = new Dictionary<string, string>(StringComparer.Ordinal);
        parameters = parsed;
        reason = string.Empty;
        if (string.IsNullOrWhiteSpace(value)) return true;
        foreach (string pair in value.Split('&', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            string[] parts = pair.Split('=', 2);
            string key = Uri.UnescapeDataString(parts[0]);
            string item = parts.Length == 2 ? Uri.UnescapeDataString(parts[1]) : string.Empty;
            if (string.IsNullOrWhiteSpace(key) || key is "snapshot_token" or "page" || !parsed.TryAdd(key, item))
            {
                parameters = null;
                reason = "QUERY_PARAMETER_INVALID_OR_DUPLICATE";
                return false;
            }
        }
        return true;
    }

    private void UpsertQuerySection(PageQueryDefinition query, FunctionalPageProjection result)
    {
        PageProjection page = result.State;
        UpsertSection(new QuerySectionProjection(
            query.FunctionalGroup,
            query.ServiceId,
            query.OperationId,
            page.SnapshotId,
            page.LoadState,
            page.IntegritySummary,
            result.Binding,
            result.Items,
            page.SourceRefs,
            page.Issues,
            page.IsStale,
            page.PartialSections.Count > 0 || page.LoadState == "PARTIAL",
            page.RestrictedSections.Count > 0 || page.LoadState == "RESTRICTED"));
    }

    private void UpsertSelectionRequired(PageQueryDefinition query, string reason)
    {
        var selection = QuerySelection.Empty;
        UpsertSection(new QuerySectionProjection(
            query.FunctionalGroup, query.ServiceId, query.OperationId, SnapshotId, "SELECTION_REQUIRED", "NOT_EVALUATED",
            new QueryBindingProjection(query.ServiceId, query.OperationId, SnapshotId, selection, query.SelectorKey),
            [], [], [new("EW-STATE-422-UNKNOWN_STATE", "UNKNOWN_STATE", $"{reason}: {query.RequirementSummary}", "INFO")], false, false, false));
    }

    private void UpsertFailedSection(PageQueryDefinition query, string reason)
    {
        var selection = QuerySelection.Empty;
        UpsertSection(new QuerySectionProjection(
            query.FunctionalGroup, query.ServiceId, query.OperationId, SnapshotId, "ERROR", "NOT_EVALUATED",
            new QueryBindingProjection(query.ServiceId, query.OperationId, SnapshotId, selection, query.SelectorKey),
            [], [], [new("EW-GUI-500-QUERY_FAILED", "QUERY_FAILED", "This section failed; other page sections remain readable.", "ERROR", reason)],
            false, false, false));
    }

    private void UpsertSection(QuerySectionProjection section)
    {
        QuerySectionProjection? existing = QuerySections.FirstOrDefault(item =>
            item.ServiceId == section.ServiceId && item.OperationId == section.OperationId);
        if (existing is not null) QuerySections.Remove(existing);
        QuerySections.Add(section);
        Replace(QueryGroups, QuerySections
            .GroupBy(item => item.FunctionalGroup, StringComparer.Ordinal)
            .OrderBy(group => group.Key, StringComparer.Ordinal)
            .Select(group => new QueryGroupProjection(group.Key, group
                .OrderBy(item => item.ServiceId, StringComparer.Ordinal)
                .ThenBy(item => item.OperationId, StringComparer.Ordinal)
                .ToArray())));
    }

    private string BuildCurrentDeepLink()
    {
        DeepLink? link = _activeDeepLink;
        if (link is null) return $"{DeepLinkRoute}?snapshot={Uri.EscapeDataString(SnapshotId)}";
        var query = new SortedDictionary<string, string>(
            link.Query.ToDictionary(item => item.Key, item => item.Value, StringComparer.Ordinal),
            StringComparer.Ordinal)
        {
            ["snapshot"] = SnapshotId,
        };
        if (!string.IsNullOrWhiteSpace(QueryRevisionId)) query["revision"] = QueryRevisionId;
        if (!string.IsNullOrWhiteSpace(QuerySha256)) query["sha256"] = QuerySha256.ToLowerInvariant();
        if (!string.IsNullOrWhiteSpace(QuerySelector)) query["selector"] = QuerySelector;
        if (!string.IsNullOrWhiteSpace(QueryFilter)) query["filter"] = QueryFilter;
        string suffix = string.Join('&', query.Select(item =>
            $"{Uri.EscapeDataString(item.Key)}={Uri.EscapeDataString(item.Value)}"));
        return $"elba://{link.Route}/{Uri.EscapeDataString(link.ObjectId)}?{suffix}";
    }

    private static string? NullIfWhiteSpace(string value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();

    private PermissionProjection? SelectedPermission =>
        PermissionDecisions.FirstOrDefault(item => item.CommandType == SelectedCommandType && item.IsContentBound);

    private bool CanSubmitDryRun() =>
        _facade.HasCommandSigningContext
        && SelectedCommandType is not null
        && !IsBusy
        && !IsStale
        && LoadState is not ("LOADING" or "ERROR" or "STALE" or "RESTRICTED")
        && SelectedPermission is { } permission
        && TryCreatePreparation(permission, dryRun: true, confirmedWritePlanHash: null, out _, out _);

    public async Task SubmitDryRunAsync(CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        PermissionProjection? permission = SelectedPermission;
        if (!CanSubmitDryRun() || SelectedCommandType is null || permission is null)
        {
            LastCommandResult = "COMMAND_SIGNING_CONTEXT_REQUIRED: no authority or signature is inferred from the UI.";
            return;
        }
        ClearPendingConfirmation();
        try
        {
            if (!TryCreatePreparation(permission, dryRun: true, confirmedWritePlanHash: null, out CommandPreparationRequest? request, out string reason))
                throw new InvalidOperationException(reason);
            PreparedCommand prepared = await _facade.PrepareCommandAsync(request!, cancellationToken);
            ValidatePrepared(prepared, request!, confirmedWritePlanHash: null);
            CommandResultProjection result = await _facade.SubmitAsync(prepared.Envelope, cancellationToken);
            if (result.ChangedDestinations.Count != 0)
                throw new InvalidOperationException("DRY_RUN_CHANGED_DESTINATION");
            CaptureAuthoritativeResult(result);
            LastCommandAuthority = result.AuthorizationDecisionRef is { } authority
                ? RefSummary(authority) : "NO SERVER AUTHORIZATION DECISION";
            LastCommandReceipt = ResultReceiptSummary(result);
            LastCommandResult = result.DisplayText;
            string? successorCommit = CommitForValidator(SelectedCommandType);
            if ((!ZeroWriteValidationCommands.Contains(SelectedCommandType) || successorCommit is not null) && IsSuccessful(result))
            {
                ValidateAuthoritativePlan(result);
                _pendingMutation = prepared;
                _pendingPreparation = request;
                _pendingAuthoritativeWritePlan = result.WritePlan!.Value.Clone();
                _pendingAuthoritativeWritePlanHash = result.WritePlanHash;
                _pendingValidationReceiptRef = result.ValidationReceiptRef;
                _pendingCommitCommandType = successorCommit ?? SelectedCommandType;
                _pendingCommitParameters = successorCommit is null
                    ? request!.Parameters.Clone()
                    : BuildSuccessorCommitParameters(successorCommit, request!.Parameters, result);
                RaisePendingConfirmationProperties();
            }
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            ClearPendingConfirmation();
            LastCommandResult = $"COMMAND_DRY_RUN_FAILED:{StableReason(exception)}";
        }
    }

    public async Task ConfirmAndCommitAsync(CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        PreparedCommand? dryRun = _pendingMutation;
        if (!CanConfirmCommit() || dryRun is null)
        {
            LastCommandResult = "EXACT_CONFIRMATION_REQUIRED";
            return;
        }
        string writePlanHash = _pendingAuthoritativeWritePlanHash!;
        TypedRef validationReceipt = _pendingValidationReceiptRef!;
        try
        {
            ValidatePendingPlanBinding();
            if (!TryBuildPendingCommitRequest(out CommandPreparationRequest? request, out string reason))
                throw new InvalidOperationException(reason);
            CommandPreparationRequest boundRequest = BindValidationReceipt(request!, validationReceipt);
            PreparedCommand commit = await _facade.PrepareCommandAsync(boundRequest, cancellationToken);
            ValidatePrepared(commit, boundRequest, confirmedWritePlanHash: writePlanHash);
            string signedEnvelopeHash = EnvelopeBindingHash(commit.Envelope);
            CommandResultProjection result = await _facade.SubmitAsync(commit.Envelope, cancellationToken);
            if (EnvelopeBindingHash(commit.Envelope) != signedEnvelopeHash)
                throw new InvalidOperationException("SIGNED_COMMIT_ENVELOPE_MUTATED_AFTER_SUBMIT");
            ValidateCommitResult(result, writePlanHash, validationReceipt);
            CaptureAuthoritativeResult(result);
            LastCommandAuthority = result.AuthorizationDecisionRef is { } authority
                ? RefSummary(authority) : "NO SERVER AUTHORIZATION DECISION";
            LastCommandReceipt = ResultReceiptSummary(result);
            LastCommandResult = result.DisplayText;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            LastCommandResult = $"COMMAND_COMMIT_FAILED:{StableReason(exception)}";
        }
        finally
        {
            // Confirmation is single-use. A retry always requires a fresh
            // state/permission evaluation, draft, nonce, and signature.
            ClearPendingConfirmation();
        }
    }

    private bool CanConfirmCommit() =>
        _facade.HasCommandSigningContext
        && _pendingMutation is not null
        && _pendingAuthoritativeWritePlan is not null
        && IsSha256(_pendingAuthoritativeWritePlanHash)
        && IsDurableValidationReceipt(_pendingValidationReceiptRef)
        && ConfirmationAcknowledged
        && !IsBusy
        && !IsStale
        && _pendingMutation.Envelope.ExpectedSnapshotId == SnapshotId
        && TryBuildPendingCommitRequest(out _, out _);

    private bool TryBuildPendingCommitRequest(out CommandPreparationRequest? request, out string reason)
    {
        request = null;
        reason = "PENDING_COMMIT_BINDING_INVALID";
        if (_pendingPreparation is null
            || _pendingCommitCommandType is null
            || _pendingCommitParameters is not { } parameters
            || !IsSha256(_pendingAuthoritativeWritePlanHash)) return false;
        PermissionProjection? permission = PermissionDecisions.FirstOrDefault(item =>
            item.CommandType == _pendingCommitCommandType && item.IsContentBound);
        if (permission is null)
        {
            reason = "COMMIT_PERMISSION_REQUIRED";
            return false;
        }
        if (!TryCreatePreparation(
                permission,
                dryRun: false,
                confirmedWritePlanHash: _pendingAuthoritativeWritePlanHash,
                out request,
                out reason,
                _pendingCommitCommandType,
                parameters)) return false;
        bool same = _pendingCommitCommandType == _pendingPreparation.CommandType
            ? SameIntent(_pendingPreparation, request!)
            : SameCallerIntent(_pendingPreparation, request!);
        if (!same)
        {
            request = null;
            reason = "CONFIRMED_CALLER_MATERIAL_CHANGED";
            return false;
        }
        return true;
    }

    private void ValidatePrepared(PreparedCommand prepared, CommandPreparationRequest request, string? confirmedWritePlanHash)
    {
        CommandEnvelope envelope = prepared.Envelope;
        if (envelope.CommandType != request.CommandType
            || envelope.RequestedAction != $"CONTROL_COMMAND::{request.CommandType}"
            || envelope.TargetLane != request.TargetLane
            || envelope.ExpectedSnapshotId != request.ExpectedSnapshotId
            || envelope.ExpectedRevision != request.ExpectedRevision
            || envelope.DryRun != request.DryRun
            || !SameRef(envelope.TargetSubjectRef, request.TargetSubjectRef)
            || !SameRef(envelope.PrincipalRef, request.PrincipalRef)
            || !SameRef(envelope.SessionRef, request.SessionRef)
            || !SameRef(envelope.PermissionContextRef, request.PermissionSnapshotRef)
            || !SameRef(envelope.BranchRef, request.BranchRef)
            || !SameRef(envelope.RealizationRef, request.RealizationRef)
            || !SameRefs(envelope.AuthorityRefs, request.PermissionProvenanceRefs)
            || !SameRefs(envelope.QualificationRefs, request.QualificationRefs)
            || !SameRefs(envelope.InputRefs, request.InputRefs)
            || envelope.ParametersSha256 != request.ParametersSha256
            || CanonicalJson.Sha256(envelope.Parameters) != request.ParametersSha256
            || envelope.Signature is null
            || string.IsNullOrWhiteSpace(envelope.Signature.SignatureBase64Url)
            || string.IsNullOrWhiteSpace(envelope.Signature.KeyId))
            throw new InvalidOperationException("PREPARED_COMMAND_BINDING_INVALID");
        if (request.DryRun && (envelope.WritePlanHash is not null || envelope.ConfirmationToken is not null))
            throw new InvalidOperationException("BROKER_DRY_RUN_PLAN_OR_CONFIRMATION_PROHIBITED");
        if (!request.DryRun && (envelope.WritePlanHash != confirmedWritePlanHash || string.IsNullOrWhiteSpace(envelope.ConfirmationToken)))
            throw new InvalidOperationException("CONFIRMATION_BINDING_INVALID");
    }

    private void CaptureAuthoritativeResult(CommandResultProjection result)
    {
        LastAuthoritativeWritePlan = result.WritePlan is { } plan
            ? System.Text.Encoding.UTF8.GetString(CanonicalJson.Serialize(plan))
            : "NO AUTHORITATIVE SERVER WRITE PLAN";
        LastAuthoritativeWritePlanHash = result.WritePlanHash ?? "NO AUTHORITATIVE SERVER WRITE PLAN HASH";
        LastValidationReceipt = result.ValidationReceiptRef is { } receipt
            ? RefSummary(receipt) : "NO VALIDATION RECEIPT";
    }

    private static void ValidateAuthoritativePlan(CommandResultProjection result)
    {
        if (result.WritePlan is not { } plan || !IsSha256(result.WritePlanHash))
            throw new InvalidOperationException("AUTHORITATIVE_WRITE_PLAN_REQUIRED");
        if (CanonicalJson.Sha256(plan) != result.WritePlanHash)
            throw new InvalidOperationException("AUTHORITATIVE_WRITE_PLAN_HASH_MISMATCH");
        if (!IsDurableValidationReceipt(result.ValidationReceiptRef))
            throw new InvalidOperationException("DURABLE_VALIDATION_RECEIPT_REQUIRED");
    }

    private void ValidatePendingPlanBinding()
    {
        if (_pendingAuthoritativeWritePlan is not { } plan
            || !IsSha256(_pendingAuthoritativeWritePlanHash)
            || CanonicalJson.Sha256(plan) != _pendingAuthoritativeWritePlanHash)
            throw new InvalidOperationException("PENDING_WRITE_PLAN_TAMPERED");
        if (!IsDurableValidationReceipt(_pendingValidationReceiptRef))
            throw new InvalidOperationException("PENDING_VALIDATION_RECEIPT_INVALID");
    }

    private static CommandPreparationRequest BindValidationReceipt(
        CommandPreparationRequest request,
        TypedRef validationReceipt)
    {
        if (!IsDurableValidationReceipt(validationReceipt)
            || request.InputRefs.Any(reference => SameRef(reference, validationReceipt)))
            throw new InvalidOperationException("VALIDATION_RECEIPT_BINDING_INVALID");
        return request with { InputRefs = request.InputRefs.Concat([validationReceipt]).ToArray() };
    }

    private void ValidateCommitResult(
        CommandResultProjection result,
        string writePlanHash,
        TypedRef validationReceipt)
    {
        if (!IsSuccessful(result)) throw new InvalidOperationException(result.ErrorCode ?? "COMMIT_NOT_SUCCESSFUL");
        if (result.WritePlan is not { } plan
            || result.WritePlanHash != writePlanHash
            || CanonicalJson.Sha256(plan) != writePlanHash
            || _pendingAuthoritativeWritePlan is not { } pendingPlan
            || CanonicalJson.Sha256(pendingPlan) != writePlanHash)
            throw new InvalidOperationException("COMMIT_WRITE_PLAN_DIFFERS_FROM_CONFIRMED_PLAN");
        if (result.ValidationReceiptRef is not { } returnedReceipt || !SameRef(returnedReceipt, validationReceipt))
            throw new InvalidOperationException("COMMIT_VALIDATION_RECEIPT_MISMATCH");
    }

    private static bool IsDurableValidationReceipt(TypedRef? reference) =>
        reference is
        {
            RefType: "object",
            ObjectId: not null,
            RevisionId: not null,
            Sha256.Length: 64,
        }
        && reference.ObjectId == $"urn:elba:audit-receipt:{reference.Sha256.ToLowerInvariant()}"
        && !string.IsNullOrWhiteSpace(reference.RevisionId)
        && IsSha256(reference.Sha256);

    private static string EnvelopeBindingHash(CommandEnvelope envelope) =>
        CanonicalJson.Sha256(JsonSerializer.SerializeToElement(envelope, ProtocolJson.Options));

    private static string? PlanField(JsonElement plan, string property) =>
        plan.ValueKind == JsonValueKind.Object
        && plan.TryGetProperty(property, out JsonElement value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static string? CommitForValidator(string commandType) => commandType switch
    {
        "canon_delivery.validate" => "canon_delivery.commit",
        "governance_package.validate" => "governance_package.commit",
        _ => null,
    };

    private static JsonElement BuildSuccessorCommitParameters(
        string commitCommandType,
        JsonElement validationParameters,
        CommandResultProjection result)
    {
        if (commitCommandType == "governance_package.commit") return validationParameters.Clone();
        if (commitCommandType != "canon_delivery.commit"
            || validationParameters.ValueKind != JsonValueKind.Object
            || !validationParameters.TryGetProperty("package", out JsonElement package)
            || !validationParameters.TryGetProperty("expected_package_sha256", out JsonElement expectedPackage)
            || !validationParameters.TryGetProperty("authority_envelope", out JsonElement authority))
            throw new InvalidOperationException("SUCCESSOR_COMMIT_CALLER_MATERIAL_INVALID");
        return JsonSerializer.SerializeToElement(new Dictionary<string, object?>(StringComparer.Ordinal)
        {
            ["package"] = package.Clone(),
            ["expected_package_sha256"] = expectedPackage.Clone(),
            ["authority_envelope"] = authority.Clone(),
        }, ProtocolJson.Options);
    }

    private static bool SameCallerIntent(CommandPreparationRequest validation, CommandPreparationRequest commit) =>
        CallerBindingHash(validation) == CallerBindingHash(commit);

    private static string CallerBindingHash(CommandPreparationRequest request) =>
        CanonicalJson.Sha256(JsonSerializer.SerializeToElement(new
        {
            CommandFamily = request.CommandType.StartsWith("canon_delivery.", StringComparison.Ordinal) ? "canon_delivery"
                : request.CommandType.StartsWith("governance_package.", StringComparison.Ordinal) ? "governance_package"
                : request.CommandType,
            request.TargetLane,
            request.ExpectedSnapshotId,
            request.ExpectedRevision,
            request.TargetSubjectRef,
            request.PrincipalRef,
            request.SessionRef,
            request.PermissionSnapshotRef,
            request.PermissionProvenanceRefs,
            request.BranchRef,
            request.RealizationRef,
            request.QualificationRefs,
            request.InputRefs,
            CallerParameters = CallerParameters(request.CommandType, request.Parameters),
        }, ProtocolJson.Options));

    private static JsonElement CallerParameters(string commandType, JsonElement parameters)
    {
        if (commandType.StartsWith("canon_delivery.", StringComparison.Ordinal))
        {
            return JsonSerializer.SerializeToElement(new Dictionary<string, JsonElement>(StringComparer.Ordinal)
            {
                ["package"] = parameters.GetProperty("package").Clone(),
                ["expected_package_sha256"] = parameters.GetProperty("expected_package_sha256").Clone(),
                ["authority_envelope"] = parameters.GetProperty("authority_envelope").Clone(),
            }, ProtocolJson.Options);
        }
        if (commandType.StartsWith("governance_package.", StringComparison.Ordinal))
            return JsonSerializer.SerializeToElement(new Dictionary<string, JsonElement>(StringComparer.Ordinal)
            {
                ["package"] = parameters.GetProperty("package").Clone(),
            }, ProtocolJson.Options);
        return parameters.Clone();
    }

    private bool TryCreatePreparation(
        PermissionProjection permission,
        bool dryRun,
        string? confirmedWritePlanHash,
        out CommandPreparationRequest? request,
        out string reason,
        string? commandTypeOverride = null,
        JsonElement? parametersOverride = null)
    {
        request = null;
        reason = "INTENT_VALID";
        string? commandType = commandTypeOverride ?? SelectedCommandType;
        if (_facade.SessionRef is not { } sessionRef) return FailIntent("CONTROL_SESSION_REF_REQUIRED", out reason);
        if (commandType is null || !int.TryParse(CommandExpectedRevision, out int expectedRevision) || expectedRevision < 0)
            return FailIntent("EXPECTED_REVISION_INVALID", out reason);
        if (!TryParseRef(CommandBranchRefJson, out TypedRef? branchRef)) return FailIntent("BRANCH_REF_INVALID", out reason);
        if (!TryParseRef(CommandRealizationRefJson, out TypedRef? realizationRef)) return FailIntent("REALIZATION_REF_INVALID", out reason);
        if (!TryParseRefs(CommandQualificationRefsJson, out IReadOnlyList<TypedRef>? qualificationRefs)) return FailIntent("QUALIFICATION_REFS_INVALID", out reason);
        if (!TryParseRefs(CommandInputRefsJson, out IReadOnlyList<TypedRef>? inputRefs)) return FailIntent("INPUT_REFS_INVALID", out reason);
        JsonElement parameters;
        if (parametersOverride is { } supplied)
        {
            parameters = supplied.Clone();
        }
        else
        {
            try
            {
                using JsonDocument document = JsonDocument.Parse(CommandParametersJson);
                parameters = document.RootElement.Clone();
            }
            catch (JsonException) { return FailIntent("PARAMETERS_JSON_INVALID", out reason); }
        }
        if (!SchemaBoundCommandIntentProvider.TryValidate(commandType, parameters, permission.PermissionSnapshotRef!, SnapshotId, out reason)) return false;
        string parametersSha256 = CanonicalJson.Sha256(parameters);
        CommandIntentDescriptor descriptor = SchemaBoundCommandIntentProvider.Describe(commandType);
        request = new(
            commandType, TargetLaneFor(commandType), SnapshotId, expectedRevision,
            permission.SubjectRef!, permission.PrincipalRef!, sessionRef, permission.PermissionSnapshotRef!, permission.ProvenanceRefs!,
            branchRef!, realizationRef!, qualificationRefs!, inputRefs!, parameters, parametersSha256,
            descriptor.SchemaId, dryRun, confirmedWritePlanHash);
        return true;
    }

    private static bool TryParseRef(string value, out TypedRef? reference)
    {
        reference = null;
        try { reference = JsonSerializer.Deserialize<TypedRef>(value, ProtocolJson.Options); }
        catch (JsonException) { return false; }
        return reference is not null && reference.RefType == "object" && !string.IsNullOrWhiteSpace(reference.ObjectId)
            && !string.IsNullOrWhiteSpace(reference.RevisionId) && IsSha256(reference.Sha256);
    }

    private static bool TryParseRefs(string value, out IReadOnlyList<TypedRef>? references)
    {
        references = null;
        try { references = JsonSerializer.Deserialize<TypedRef[]>(value, ProtocolJson.Options); }
        catch (JsonException) { return false; }
        return references is not null && references.All(item => item.RefType == "object" && !string.IsNullOrWhiteSpace(item.ObjectId)
            && !string.IsNullOrWhiteSpace(item.RevisionId) && IsSha256(item.Sha256));
    }

    private static bool SameRefs(IReadOnlyList<TypedRef> left, IReadOnlyList<TypedRef> right) =>
        left.Count == right.Count && left.Zip(right).All(pair => SameRef(pair.First, pair.Second));

    private static bool SameIntent(CommandPreparationRequest left, CommandPreparationRequest right) =>
        IntentBindingHash(left) == IntentBindingHash(right);

    private static string IntentBindingHash(CommandPreparationRequest request) => CanonicalJson.Sha256(JsonSerializer.SerializeToElement(new
    {
        request.CommandType,
        request.TargetLane,
        request.ExpectedSnapshotId,
        request.ExpectedRevision,
        request.TargetSubjectRef,
        request.PrincipalRef,
        request.SessionRef,
        request.PermissionSnapshotRef,
        request.PermissionProvenanceRefs,
        request.BranchRef,
        request.RealizationRef,
        request.QualificationRefs,
        request.InputRefs,
        request.ParametersSha256,
        request.IntentSchemaId,
    }, ProtocolJson.Options));

    private void ApplyIntentDescriptor()
    {
        if (SelectedCommandType is null)
        {
            _commandIntentSchemaId = "NO_COMMAND_SELECTED";
            _commandParametersJson = "{}";
        }
        else
        {
            CommandIntentDescriptor descriptor = SchemaBoundCommandIntentProvider.Describe(SelectedCommandType);
            _commandIntentSchemaId = descriptor.SchemaId;
            _commandParametersJson = descriptor.ParameterTemplateJson;
        }
        Raise(nameof(CommandIntentSchemaId));
        Raise(nameof(CommandParametersJson));
        Raise(nameof(CommandIntentStatus));
        Raise(nameof(CommandIntentBindingHash));
    }

    private void IntentChanged()
    {
        ClearPendingConfirmation();
        Raise(nameof(CommandIntentStatus));
        Raise(nameof(CommandIntentBindingHash));
        SubmitDryRunCommand.RaiseCanExecuteChanged();
    }

    private static bool FailIntent(string value, out string reason) { reason = value; return false; }

    private static bool SameRef(TypedRef left, TypedRef right) =>
        left.RefType == right.RefType && left.ObjectId == right.ObjectId && left.RevisionId == right.RevisionId &&
        string.Equals(left.Sha256, right.Sha256, StringComparison.OrdinalIgnoreCase);

    private static string RefSummary(TypedRef value) => $"{value.ObjectId}@{value.RevisionId}#{value.Sha256}";

    private static bool IsSuccessful(CommandResultProjection result) =>
        result.ErrorCode is null && result.Status is "ACCEPTED" or "COMPLETED";

    private static bool IsSha256(string? value) =>
        value is { Length: 64 } && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f' or >= 'A' and <= 'F');

    private static string ResultReceiptSummary(CommandResultProjection result) =>
        $"authorization={result.AuthorizationDecisionRef?.Sha256 ?? "UNAVAILABLE"}; validation={result.ValidationReceiptRef?.Sha256 ?? "UNAVAILABLE"}; audit={result.AuditReceiptRef?.Sha256 ?? "UNAVAILABLE"}";

    private static string StableReason(Exception exception) =>
        exception is Services.Transport.ProtocolException protocol ? protocol.ReasonKey : exception.Message;

    private void ClearPendingConfirmation()
    {
        _pendingMutation = null;
        _pendingPreparation = null;
        _pendingAuthoritativeWritePlan = null;
        _pendingAuthoritativeWritePlanHash = null;
        _pendingValidationReceiptRef = null;
        _pendingCommitCommandType = null;
        _pendingCommitParameters = null;
        _confirmationAcknowledged = false;
        Raise(nameof(ConfirmationAcknowledged));
        RaisePendingConfirmationProperties();
    }

    private void RaisePendingConfirmationProperties()
    {
        Raise(nameof(PendingWritePlanHash));
        Raise(nameof(PendingCommandType));
        Raise(nameof(PendingWritePlan));
        Raise(nameof(PendingValidationReceipt));
        Raise(nameof(PendingTarget));
        Raise(nameof(PendingIntentBindingHash));
        Raise(nameof(PendingBranchRef));
        Raise(nameof(PendingRealizationRef));
        Raise(nameof(PendingParametersSha256));
        Raise(nameof(PendingInputRefs));
        Raise(nameof(PendingRollbackSemantics));
        Raise(nameof(HasPendingConfirmation));
        ConfirmCommitCommand.RaiseCanExecuteChanged();
    }

    private static void Replace<T>(ObservableCollection<T> target, IEnumerable<T> values)
    {
        target.Clear();
        foreach (T value in values) target.Add(value);
    }
}
