namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ReviewAssignmentViewModel() : DialogViewModelBase("Review assignment") { public string SubmissionHash { get; set; } = ""; public string ReviewerRef { get; set; } = ""; public string IndependenceAssessmentRef { get; set; } = ""; }
