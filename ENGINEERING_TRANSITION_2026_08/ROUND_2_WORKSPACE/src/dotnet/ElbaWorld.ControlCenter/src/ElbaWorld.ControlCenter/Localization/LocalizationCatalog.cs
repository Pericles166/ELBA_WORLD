using System.Globalization;
using System.Resources;

namespace ElbaWorld.ControlCenter.Localization;

/// <summary>
/// GUI-local presentation culture only. Canonical identifiers, hashes, protocol
/// bytes, status codes, and authority decisions never pass through this catalog.
/// </summary>
public static class LocalizationCatalog
{
    private static readonly ResourceManager Resources = new(
        "ElbaWorld.ControlCenter.Localization.Strings",
        typeof(LocalizationCatalog).Assembly);

    public static IReadOnlyList<string> SupportedCultures { get; } = ["en-US", "zh-CN"];
    public static CultureInfo EffectiveCulture { get; private set; } = CultureInfo.GetCultureInfo("en-US");

    public static CultureInfo ConfigureFromEnvironment()
    {
        string requested = Environment.GetEnvironmentVariable("ELBA_WORLD_GUI_LOCALE") ?? "en-US";
        EffectiveCulture = SupportedCultures.Contains(requested, StringComparer.OrdinalIgnoreCase)
            ? CultureInfo.GetCultureInfo(SupportedCultures.First(value => value.Equals(requested, StringComparison.OrdinalIgnoreCase)))
            : CultureInfo.GetCultureInfo("en-US");
        CultureInfo.CurrentUICulture = EffectiveCulture;
        CultureInfo.CurrentCulture = EffectiveCulture;
        CultureInfo.DefaultThreadCurrentUICulture = EffectiveCulture;
        CultureInfo.DefaultThreadCurrentCulture = EffectiveCulture;
        return EffectiveCulture;
    }

    public static string Get(string key, CultureInfo? culture = null) =>
        Resources.GetString(key, culture ?? EffectiveCulture) ?? $"[{key}]";
}
