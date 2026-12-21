namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class CounterfactualComparisonViewModel() : DialogViewModelBase("Counterfactual comparison") { public string BaseBranchRef { get; set; } = ""; public string ComparisonBranchRef { get; set; } = ""; public string ModelIdentity { get; set; } = ""; }
