using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.ViewModels;

namespace ElbaWorld.ControlCenter.Shell;

public sealed record NavigationItem(string Group, string Label, string Route, PageViewModelBase Page);

public static class NavigationRegistry
{
    private sealed record Definition(
        string Group,
        string Label,
        string Route,
        Func<IControlPlaneFacade, PageViewModelBase> Factory);

    private static readonly IReadOnlyList<Definition> Definitions =
    [
        new("HOME", "System Overview", "elba://overview", facade => new OverviewViewModel(facade)),
        new("WORLD", "World Explorer", "elba://world", facade => new WorldExplorerViewModel(facade)),
        new("WORLD", "Entities & Actors", "elba://entities", facade => new EntityExplorerViewModel(facade)),
        new("WORLD", "Timeline & Causality", "elba://events", facade => new TimelineCausalityViewModel(facade)),
        new("WORLD", "Branches & Uncertainty", "elba://branches", facade => new BranchUncertaintyViewModel(facade)),
        new("HISTORIOGRAPHY", "Sources & Observations", "elba://observations", facade => new SourcesObservationsViewModel(facade)),
        new("HISTORIOGRAPHY", "Research & Claims", "elba://questions", facade => new ResearchClaimsViewModel(facade)),
        new("HISTORIOGRAPHY", "Review, Synthesis & Products", "elba://submissions", facade => new ReviewProductsViewModel(facade)),
        new("CONTROL", "Operations", "elba://operations", facade => new OperationsViewModel(facade)),
        new("CONTROL", "Governance & Qualification", "elba://governance", facade => new GovernanceQualificationViewModel(facade)),
        new("CONTROL", "Provenance & Integrity", "elba://provenance", facade => new ProvenanceIntegrityViewModel(facade)),
        new("CONTROL", "Diagnostics & Settings", "elba://diagnostics", facade => new DiagnosticsSettingsViewModel(facade)),
    ];

    public static IReadOnlyList<string> PrincipalRoutes { get; } = Definitions.Select(item => item.Route).ToArray();

    public static IReadOnlyList<NavigationItem> Create(IControlPlaneFacade facade) =>
        Definitions.Select(item => new NavigationItem(item.Group, item.Label, item.Route, item.Factory(facade))).ToArray();
}
