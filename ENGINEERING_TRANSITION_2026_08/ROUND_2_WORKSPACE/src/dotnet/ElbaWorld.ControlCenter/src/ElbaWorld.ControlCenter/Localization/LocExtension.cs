using System.Windows.Markup;

namespace ElbaWorld.ControlCenter.Localization;

[MarkupExtensionReturnType(typeof(string))]
public sealed class LocExtension : MarkupExtension
{
    public string Key { get; set; } = string.Empty;

    public override object ProvideValue(IServiceProvider serviceProvider) => LocalizationCatalog.Get(Key);
}
