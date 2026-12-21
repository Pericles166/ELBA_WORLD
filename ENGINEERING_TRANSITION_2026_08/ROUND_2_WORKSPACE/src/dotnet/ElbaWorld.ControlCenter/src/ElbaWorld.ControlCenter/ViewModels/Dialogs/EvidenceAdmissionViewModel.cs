namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class EvidenceAdmissionViewModel() : DialogViewModelBase("Evidence admission") { public string ObservationRef { get; set; } = ""; public string EvidenceCeiling { get; set; } = "UNASSIGNED"; public string Decision { get; set; } = "PENDING"; }
