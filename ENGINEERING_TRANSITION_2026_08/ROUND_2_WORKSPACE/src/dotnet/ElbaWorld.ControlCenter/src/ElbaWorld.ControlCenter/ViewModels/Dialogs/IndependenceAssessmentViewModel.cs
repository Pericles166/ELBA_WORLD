namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class IndependenceAssessmentViewModel() : DialogViewModelBase("Structural independence assessment") { public string FrozenPacketHash { get; set; } = ""; public string Result { get; set; } = "NOT_EVALUATED"; public bool SharedMutableContext { get; set; } }
