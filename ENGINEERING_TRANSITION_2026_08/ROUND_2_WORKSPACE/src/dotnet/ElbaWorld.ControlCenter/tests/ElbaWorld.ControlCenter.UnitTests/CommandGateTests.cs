using ElbaWorld.ControlCenter.ViewModels.Dialogs;
namespace ElbaWorld.ControlCenter.UnitTests;
public static class CommandGateTests { public static void Run(Action<bool,string> assert){ var denied=new CommandConfirmationViewModel{Action="start",Target="world",Authority="",WritePlanHash=new string('a',64),RollbackSemantics="none",IsAuthorized=false}; assert(!denied.CanConfirm,"default-deny-confirmation"); } }
