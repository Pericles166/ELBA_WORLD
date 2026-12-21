namespace ElbaWorld.ControlCenter.Accessibility;
public static class AccessibilityPolicy
{
    public const double MinimumTextScale = 2.0;
    public static readonly string[] RequiredLoadStateText = ["IDLE", "LOADING", "READY", "EMPTY", "PARTIAL", "STALE", "RESTRICTED", "ERROR"];
    public static readonly string[] RequiredSemanticStatusText = ["UNKNOWN", "UNAUTHORIZED", "NOT_APPLICABLE", "CURRENT", "CANON", "QUALIFIED"];
    public static bool UsesTextStatus(string text) => RequiredStatusText.Any(status => text.Contains(status, StringComparison.Ordinal));
    private static IEnumerable<string> RequiredStatusText => RequiredLoadStateText.Concat(RequiredSemanticStatusText);
}
