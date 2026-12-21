namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class AgentRunProvenanceViewModel() : DialogViewModelBase("Agent run provenance") { public string AgentIdentityRef { get; set; } = ""; public string ModelRevision { get; set; } = ""; public string ToolPolicyHash { get; set; } = ""; public string AttemptId { get; set; } = ""; }
