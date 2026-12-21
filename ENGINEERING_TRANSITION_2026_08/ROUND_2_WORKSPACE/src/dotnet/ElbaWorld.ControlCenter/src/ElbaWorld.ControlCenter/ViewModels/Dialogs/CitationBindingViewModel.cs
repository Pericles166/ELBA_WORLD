namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class CitationBindingViewModel() : DialogViewModelBase("Citation binding") { public string SourceHash { get; set; } = ""; public string Locator { get; set; } = ""; public string BindingStatus { get; set; } = "NOT_EVALUATED"; }
