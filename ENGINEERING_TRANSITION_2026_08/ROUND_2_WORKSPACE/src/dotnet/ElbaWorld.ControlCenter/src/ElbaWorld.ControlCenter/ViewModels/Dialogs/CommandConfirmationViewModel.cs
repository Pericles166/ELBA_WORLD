namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class CommandConfirmationViewModel : DialogViewModelBase
{
    public CommandConfirmationViewModel() : base("Confirm authority-bound command") { }
    public required string Action { get; init; }
    public required string Target { get; init; }
    public required string Authority { get; init; }
    public required string WritePlanHash { get; init; }
    public required string RollbackSemantics { get; init; }
    public bool IsAuthorized { get; init; }
    public bool CanConfirm => IsAuthorized && !HasBlockingFinding && WritePlanHash.Length == 64;
}
