using System.Globalization;
using System.Xml.Linq;
using ElbaWorld.ControlCenter.Localization;

namespace ElbaWorld.ControlCenter.AccessibilityTests;
public static class AccessibilityTests
{
    public static void Run(Action<bool,string> assert,string root)
    {
        string shell=File.ReadAllText(Path.Combine(root,"Shell","ShellWindow.xaml"));
        assert(shell.Contains("AutomationProperties.Name",StringComparison.Ordinal),"principal-shell-accessible-name");
        assert(shell.Contains("KeyboardNavigation.TabNavigation",StringComparison.Ordinal),"principal-shell-keyboard-cycle");
        assert(shell.Contains("SkipToContent",StringComparison.Ordinal),"skip-to-content-implemented");
        assert(shell.Contains("Scrollable current page content",StringComparison.Ordinal),"scalable-scroll-layout-implemented");
        assert(shell.Contains("StatusFrontiers",StringComparison.Ordinal) && shell.Contains("StatusProjectionLabel",StringComparison.Ordinal),"status-projections-not-clock-substitutes");
        assert(shell.Contains("AllowedNextAction",StringComparison.Ordinal) && shell.Contains("Copyable canonical error code",StringComparison.Ordinal),"diagnostic-troubleshooting-is-copyable");
        string views = Path.Combine(root, "Views");
        string[] files = Directory.GetFiles(views, "*View.xaml");
        assert(files.Length == 12, "twelve-accessible-domain-views");
        assert(files.All(path => !File.ReadAllText(path).Contains("OperationalPage", StringComparison.Ordinal)), "no-generic-operational-placeholder-view");
        assert(File.ReadAllText(Path.Combine(views, "WorldExplorerView.xaml")).Contains("ResolutionMatrix", StringComparison.Ordinal), "world-resolution-control-used");
        assert(File.ReadAllText(Path.Combine(views, "TimelineCausalityView.xaml")).Contains("CausalGraph", StringComparison.Ordinal), "timeline-causal-control-used");
        assert(files.All(path => File.ReadAllText(path).Contains("AutomationProperties.Name", StringComparison.Ordinal)), "all-domain-views-have-accessible-names");
        assert(files.All(path => File.ReadAllText(path).Contains("DomainPageHeader", StringComparison.Ordinal)), "all-domain-views-have-live-load-and-deep-link-header");
        assert(files.All(path => File.ReadAllText(path).Contains("CommandBoundaryPanel", StringComparison.Ordinal)), "all-domain-views-have-governed-command-boundary");

        string app = File.ReadAllText(Path.Combine(root, "App.xaml"));
        assert(app.Contains("Themes/HighContrast.xaml", StringComparison.Ordinal) && app.Contains("KeyboardFocusStyle", StringComparison.Ordinal), "high-contrast-and-visible-focus-resources");
        string command = File.ReadAllText(Path.Combine(root, "Controls", "CommandBoundaryPanel.xaml"));
        assert(command.Contains("AutomationProperties.HelpText", StringComparison.Ordinal) && command.Contains("ConfirmationAcknowledged", StringComparison.Ordinal), "accessible-exact-command-confirmation");
        assert(command.Contains("PendingWritePlanHash", StringComparison.Ordinal) && command.Contains("PendingRollbackSemantics", StringComparison.Ordinal), "confirmation-exposes-write-plan-and-rollback-text");

        string localization = Path.Combine(root, "Localization");
        var english = Keys(Path.Combine(localization, "Strings.en-US.resx"));
        var chinese = Keys(Path.Combine(localization, "Strings.zh-CN.resx"));
        assert(english.SetEquals(chinese) && english.Count >= 25, "english-chinese-resource-key-parity");
        assert(LocalizationCatalog.Get("Unknown", CultureInfo.GetCultureInfo("en-US")) == "Unknown", "english-resource-loads");
        assert(LocalizationCatalog.Get("Unknown", CultureInfo.GetCultureInfo("zh-CN")) == "未知", "chinese-resource-loads-without-mojibake");
        assert(shell.Contains("loc:Loc", StringComparison.Ordinal) && command.Contains("loc:Loc", StringComparison.Ordinal), "localized-shell-and-primary-command-surface");
    }

    private static HashSet<string> Keys(string path) =>
        XDocument.Load(path).Root!.Elements("data").Select(item => item.Attribute("name")!.Value).ToHashSet(StringComparer.Ordinal);
}
