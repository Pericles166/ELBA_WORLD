namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class PermissionDecisionViewModel() : DialogViewModelBase("Permission decision") { public string RequestedAction { get; set; } = ""; public string Decision { get; set; } = "DENY"; public string ReasonKey { get; set; } = "NO_EFFECTIVE_LOCAL_AUTHORITY"; public string DecisionRef { get; set; } = ""; }
