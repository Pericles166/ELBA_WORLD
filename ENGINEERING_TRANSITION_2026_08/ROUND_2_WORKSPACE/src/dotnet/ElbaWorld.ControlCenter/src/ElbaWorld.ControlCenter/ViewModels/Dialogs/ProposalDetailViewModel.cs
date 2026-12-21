namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ProposalDetailViewModel() : DialogViewModelBase("Non-executable proposal") { public string ProposalKind { get; set; } = ""; public string PayloadHash { get; set; } = ""; public string BaseSnapshotRef { get; set; } = ""; public bool IsExecutable => false; }
