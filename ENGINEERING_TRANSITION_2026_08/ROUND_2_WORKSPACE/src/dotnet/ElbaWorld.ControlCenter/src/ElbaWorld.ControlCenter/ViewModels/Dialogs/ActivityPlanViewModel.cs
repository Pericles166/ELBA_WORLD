namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ActivityPlanViewModel() : DialogViewModelBase("Immutable activity plan") { public string PlanHash { get; set; } = ""; public int NodeCount { get; set; } public string PermissionStatus { get; set; } = "UNASSIGNED"; }
