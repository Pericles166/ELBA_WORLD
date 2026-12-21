namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class AdjudicationViewModel() : DialogViewModelBase("Adjudication and dissent preservation") { public string SubmissionRef { get; set; } = ""; public string Decision { get; set; } = "PENDING"; public bool DissentPreserved { get; set; } }
