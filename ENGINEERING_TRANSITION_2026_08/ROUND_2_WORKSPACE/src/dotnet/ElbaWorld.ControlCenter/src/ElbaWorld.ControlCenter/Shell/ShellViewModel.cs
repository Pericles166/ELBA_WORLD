using System.Collections.ObjectModel;
using System.Windows.Input;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Navigation;
using ElbaWorld.ControlCenter.ViewModels;

namespace ElbaWorld.ControlCenter.Shell;

public sealed class ShellViewModel : ViewModelBase, IAsyncDisposable
{
    private readonly IControlPlaneFacade _facade;
    private readonly SynchronizationContext? _synchronizationContext;
    private NavigationItem _current;
    private string _connectionState;
    private string _persistentLoadState = "LOADING";
    private string _persistentSnapshotId = "BOOTSTRAP";
    private DateTimeOffset _persistentSnapshotAsOf;
    private string _persistentIntegritySummary = "NOT_EVALUATED";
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
    public ShellViewModel(IControlPlaneFacade facade)
    {
        _facade = facade;
        _synchronizationContext = SynchronizationContext.Current;
        _connectionState = facade.ConnectionState;
        facade.ConnectionStateChanged += OnConnectionStateChanged;
        Navigation = new ObservableCollection<NavigationItem>(NavigationRegistry.Create(facade));
        _current = Navigation[0];
        NavigateCommand = new RelayCommand(value => { if (value is NavigationItem item) Current = item; });
        OpenIssueTrayCommand = new RelayCommand(_ => IssueTrayOpen = !IssueTrayOpen);
        RefreshShellCommand = new AsyncRelayCommand(RefreshShellAsync);
        InAppNavigationSession.Shared.NavigationRequested += NavigateDeepLink;
        _ = RefreshPersistentStatusAsync(CancellationToken.None);
    }
    public ObservableCollection<NavigationItem> Navigation { get; }
    public NavigationItem Current { get => _current; private set { if (Set(ref _current, value)) { Raise(nameof(CurrentPage)); Raise(nameof(CurrentRoute)); } } }
    public PageViewModelBase CurrentPage => Current.Page;
    public string CurrentRoute => Current.Route;
    public string ConnectionState { get => _connectionState; private set => Set(ref _connectionState, value); }
    public string PersistentLoadState { get => _persistentLoadState; private set => Set(ref _persistentLoadState, value); }
    public string PersistentSnapshotId { get => _persistentSnapshotId; private set => Set(ref _persistentSnapshotId, value); }
    public DateTimeOffset PersistentSnapshotAsOf { get => _persistentSnapshotAsOf; private set => Set(ref _persistentSnapshotAsOf, value); }
    public string PersistentIntegritySummary { get => _persistentIntegritySummary; private set => Set(ref _persistentIntegritySummary, value); }
    public ObservableCollection<LaneProjection> PersistentLanes { get; } = [];
    public ObservableCollection<HistoricalClockProjection> PersistentClocks { get; } = [];
    public ObservableCollection<StatusFrontierProjection> PersistentStatusFrontiers { get; } = [];
    public ObservableCollection<IssueProjection> PersistentIssues { get; } = [];
    private bool _issueTrayOpen = true;
    public bool IssueTrayOpen { get => _issueTrayOpen; set => Set(ref _issueTrayOpen, value); }
    public ICommand NavigateCommand { get; }
    public ICommand OpenIssueTrayCommand { get; }
    public AsyncRelayCommand RefreshShellCommand { get; }

    private void OnConnectionStateChanged(object? sender, EventArgs e)
    {
        if (_synchronizationContext is null) ConnectionState = _facade.ConnectionState;
        else _synchronizationContext.Post(_ => ConnectionState = _facade.ConnectionState, null);
    }

    public async Task RefreshPersistentStatusAsync(CancellationToken cancellationToken)
    {
        PersistentLoadState = "LOADING";
        try
        {
            FunctionalPageProjection result = await _facade.QueryAsync(
                new QueryInvocation(
                    "project-status-aggregator",
                    "GetSnapshot",
                    PersistentSnapshotId,
                    QuerySelection.Empty),
                cancellationToken);
            PageProjection page = result.State;
            PersistentSnapshotId = page.SnapshotId;
            PersistentSnapshotAsOf = page.SnapshotAsOf;
            PersistentLoadState = page.LoadState;
            PersistentIntegritySummary = page.IntegritySummary;
            Replace(PersistentLanes, MergeLanes(page.Lanes));
            Replace(PersistentClocks, MergeClocks(page.Clocks));
            Replace(PersistentStatusFrontiers, page.Frontiers);
            Replace(PersistentIssues, page.Issues);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // Retain the last independently rendered status snapshot.  A page
            // query or EHS/provider failure cannot erase or replace these lanes.
            PersistentLoadState = PersistentSnapshotId == "BOOTSTRAP" ? "ERROR" : "STALE";
            PersistentIssues.Add(new(
                "EW-GUI-500-QUERY_FAILED",
                "QUERY_FAILED",
                "Persistent lanes, frontiers, and clocks retain their last rendered values.",
                "ERROR",
                exception is Services.Transport.ProtocolException protocol ? protocol.ReasonKey : exception.GetType().Name));
            if (PersistentLanes.Count == 0) Replace(PersistentLanes, MergeLanes([]));
            if (PersistentClocks.Count == 0) Replace(PersistentClocks, MergeClocks([]));
        }
    }

    private async Task RefreshShellAsync(CancellationToken cancellationToken)
    {
        await RefreshPersistentStatusAsync(cancellationToken);
        await Current.Page.RefreshPageAsync(cancellationToken);
    }

    public async ValueTask DisposeAsync()
    {
        _facade.ConnectionStateChanged -= OnConnectionStateChanged;
        InAppNavigationSession.Shared.NavigationRequested -= NavigateDeepLink;
        await _facade.DisposeAsync();
    }

    private void NavigateDeepLink(DeepLink link)
    {
        string root = link.Route switch
        {
            "entity" => "entities",
            "event" => "events",
            "branch" or "proposal" => "branches",
            "source" or "access-event" or "observation" => "observations",
            "question" or "activity-plan" or "agent-run" or "evidence-item" or "citation" or "claim" or "claim-evidence-link" or "explanation" or "comparison" => "questions",
            "submission" or "independence" or "synthesis" or "revision" or "product" => "submissions",
            "qualification" => "governance",
            "artifact" => "provenance",
            _ => link.Route,
        };
        NavigationItem? target = Navigation.FirstOrDefault(item =>
            string.Equals(new Uri(item.Route).Host, root, StringComparison.OrdinalIgnoreCase));
        if (target is null) return;
        Current = target;
        _ = target.Page.ApplyDeepLinkAsync(link, CancellationToken.None);
    }

    private static IReadOnlyList<LaneProjection> MergeLanes(IReadOnlyList<LaneProjection> lanes)
    {
        var mapped = lanes.ToDictionary(item => item.Kind, StringComparer.Ordinal);
        return LaneKinds.Select(kind => mapped.GetValueOrDefault(kind)
            ?? new LaneProjection(kind, null, "UNKNOWN", "UNKNOWN", null, null, "NO_CONTRIBUTION", null)).ToArray();
    }

    private static IReadOnlyList<HistoricalClockProjection> MergeClocks(IReadOnlyList<HistoricalClockProjection> clocks)
    {
        var mapped = clocks.ToDictionary(item => item.Kind, StringComparer.Ordinal);
        return ClockKinds.Select(kind => mapped.GetValueOrDefault(kind)
            ?? new HistoricalClockProjection(kind, null, "UNKNOWN", "UNKNOWN", null, null, "NO_CONTRIBUTION")).ToArray();
    }

    private static void Replace<T>(ObservableCollection<T> target, IEnumerable<T> values)
    {
        target.Clear();
        foreach (T value in values) target.Add(value);
    }
}

public sealed class RelayCommand(Action<object?> action, Predicate<object?>? canExecute = null) : ICommand
{
    public event EventHandler? CanExecuteChanged;
    public bool CanExecute(object? parameter) => canExecute?.Invoke(parameter) ?? true;
    public void Execute(object? parameter) => action(parameter);
    public void RaiseCanExecuteChanged() => CanExecuteChanged?.Invoke(this, EventArgs.Empty);
}
