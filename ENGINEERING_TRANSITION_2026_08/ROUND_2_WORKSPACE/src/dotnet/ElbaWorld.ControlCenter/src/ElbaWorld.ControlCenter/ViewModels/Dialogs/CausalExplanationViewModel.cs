namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class CausalExplanationViewModel() : DialogViewModelBase("Causal explanation") { public string ClaimRef { get; set; } = ""; public string RivalCount { get; set; } = "0"; public string ClaimCeiling { get; set; } = "EXPLORATORY"; }
