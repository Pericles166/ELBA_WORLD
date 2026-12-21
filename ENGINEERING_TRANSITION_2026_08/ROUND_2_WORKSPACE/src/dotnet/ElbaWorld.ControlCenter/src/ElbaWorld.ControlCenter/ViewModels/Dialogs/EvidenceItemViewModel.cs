namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class EvidenceItemViewModel() : DialogViewModelBase("Evidence item") { public string ObservationRef { get; set; } = ""; public string AdmissionRef { get; set; } = ""; public string CustodyStatus { get; set; } = "UNKNOWN"; }
