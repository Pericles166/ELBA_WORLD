using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Navigation;
using ElbaWorld.ControlCenter.Shell;
using ElbaWorld.ControlCenter.ViewModels;

namespace ElbaWorld.ControlCenter.UnitTests;

public static class ViewModelStateTests
{
    public static async Task Run(Action<bool, string> assert)
    {
        var facade = new UnavailableControlPlaneFacade("TEST");
        var vm = new OverviewViewModel(facade);
        await Task.Delay(50);
        assert(vm.LoadState == "PARTIAL", "degraded-service-maps-to-valid-partial-load-state");
        assert(vm.Errors.Count > 0, "degraded-reason-visible");
        assert(vm.DomainSections.Count == 10 && vm.DomainSummary.Contains("Independent clocks", StringComparison.Ordinal), "domain-specific-overview-state");

        var shell = new ShellViewModel(facade);
        PageViewModelBase overview = shell.CurrentPage;
        await overview.CopyCurrentDeepLinkAsync(CancellationToken.None);
        assert(InAppNavigationSession.Shared.LastCopiedDeepLink == overview.CurrentDeepLink, "deep-link-copy-recorded");
        await overview.OpenEvidenceAsync(CancellationToken.None);
        assert(shell.CurrentRoute == "elba://provenance", "evidence-navigation-stays-in-app");
        assert(overview.LastNavigationResult.StartsWith("NAVIGATED_IN_APP:provenance", StringComparison.Ordinal), "evidence-navigation-result-visible");

        var pages = NavigationRegistry.Create(facade);
        assert(pages.Select(item => item.Page.DomainSummary).Distinct().Count() == 12, "twelve-domain-specific-presentations");
        assert(pages.All(item => item.Page.DomainSections.Count >= 5), "every-screen-declares-complete-domain-sections");
    }
}
