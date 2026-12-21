namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class RevisionWorkbenchViewModel() : DialogViewModelBase("Immutable revision workbench") { public string PredecessorRef { get; set; } = ""; public string ChangeSetHash { get; set; } = ""; public string DependencyImpactRef { get; set; } = ""; }
