using ElbaWorld.ControlCenter.Models.Presentation;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IDialogService { Task<bool> ConfirmAsync(DialogRequest request,CancellationToken cancellationToken); }
