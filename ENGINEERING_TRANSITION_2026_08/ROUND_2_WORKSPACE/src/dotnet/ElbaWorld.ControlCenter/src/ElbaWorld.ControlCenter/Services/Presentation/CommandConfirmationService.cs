using ElbaWorld.ControlCenter.ViewModels.Dialogs;
namespace ElbaWorld.ControlCenter.Services.Presentation;
public sealed class CommandConfirmationService
{
    public bool CanConfirm(CommandConfirmationViewModel value) => value.CanConfirm && !string.IsNullOrWhiteSpace(value.Action) && !string.IsNullOrWhiteSpace(value.Target) && !string.IsNullOrWhiteSpace(value.Authority);
}
