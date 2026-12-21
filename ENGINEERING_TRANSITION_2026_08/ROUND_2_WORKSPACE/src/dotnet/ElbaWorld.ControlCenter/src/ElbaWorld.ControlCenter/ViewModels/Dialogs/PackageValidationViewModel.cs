namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class PackageValidationViewModel() : DialogViewModelBase("Package structure, hash, signature, authority and state binding") { public string PackageHash { get; set; } = ""; public string WritePlanHash { get; set; } = ""; }
