static string FindWorkspace()
{
    DirectoryInfo? current = new(Directory.GetCurrentDirectory());
    while (current is not null)
    {
        if (Directory.Exists(Path.Combine(current.FullName, "src", "dotnet", "ElbaWorld.ControlCenter"))) return current.FullName;
        current = current.Parent;
    }
    throw new DirectoryNotFoundException("Round-2 workspace not found.");
}
static void Assert(bool value, string name) { if (!value) throw new InvalidOperationException($"FAIL: {name}"); Console.WriteLine($"PASS: {name}"); }

string root = Path.Combine(FindWorkspace(), "src", "dotnet", "ElbaWorld.ControlCenter", "src", "ElbaWorld.ControlCenter");
string shell = File.ReadAllText(Path.Combine(root, "Shell", "ShellWindow.xaml"));
string ribbon = File.ReadAllText(Path.Combine(root, "Controls", "LaneRibbon.xaml"));
string graph = File.ReadAllText(Path.Combine(root, "Controls", "CausalGraph.xaml"));
string matrix = File.ReadAllText(Path.Combine(root, "Controls", "ResolutionMatrix.xaml"));
Assert(shell.Contains("KeyboardNavigation.TabNavigation", StringComparison.Ordinal), "keyboard-navigation-policy");
Assert(shell.Contains("AutomationProperties.Name", StringComparison.Ordinal), "shell-accessible-name");
Assert(ribbon.Contains("Kind", StringComparison.Ordinal) && ribbon.Contains("Status", StringComparison.Ordinal), "lane-text-not-color-only");
Assert(graph.Contains("equivalent table", StringComparison.Ordinal), "causal-equivalent-table");
Assert(matrix.Contains("equivalent list", StringComparison.Ordinal), "resolution-equivalent-list");
Assert(shell.Contains("ScrollViewer", StringComparison.Ordinal), "two-hundred-percent-scalable-scroll-container");
Assert(!Directory.GetFiles(root, "App.xaml", SearchOption.AllDirectories).Any(path => File.ReadAllText(path).Contains("Storyboard", StringComparison.Ordinal)), "no-required-animation");
ElbaWorld.ControlCenter.AccessibilityTests.AccessibilityTests.Run(Assert, root);
Console.WriteLine("ACCESSIBILITY TEST HARNESS PASSED");
