namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ErrorDetailViewModel() : DialogViewModelBase("Error detail") { public string WireCode { get; set; } = ""; public string ReasonKey { get; set; } = ""; public string ReceiptRef { get; set; } = ""; public string AllowedNextAction { get; set; } = "REFRESH_OR_INSPECT_EVIDENCE"; }
