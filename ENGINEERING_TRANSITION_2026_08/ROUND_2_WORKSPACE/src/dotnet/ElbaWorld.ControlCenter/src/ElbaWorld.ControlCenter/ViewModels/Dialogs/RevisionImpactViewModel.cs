namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class RevisionImpactViewModel() : DialogViewModelBase("Transitive revision impact") { public int DirectCount { get; set; } public int TransitiveCount { get; set; } public string Status { get; set; } = "NOT_EVALUATED"; }
