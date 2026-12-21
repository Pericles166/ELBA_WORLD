namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ResearchQuestionViewModel() : DialogViewModelBase("Research question and decomposition") { public string ExactWording { get; set; } = ""; public string ParentQuestionRef { get; set; } = ""; public string Status { get; set; } = "DRAFT"; }
