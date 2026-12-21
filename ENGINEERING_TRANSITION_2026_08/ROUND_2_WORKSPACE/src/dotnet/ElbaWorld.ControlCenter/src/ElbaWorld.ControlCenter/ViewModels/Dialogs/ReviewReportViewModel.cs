namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ReviewReportViewModel() : DialogViewModelBase("Immutable review report") { public string SealedSubmissionHash { get; set; } = ""; public string ReviewerRef { get; set; } = ""; public string FindingCount { get; set; } = "0"; }
