using ElbaWorld.ControlCenter.ViewModels.Dialogs;
namespace ElbaWorld.ControlCenter.UnitTests;
public static class CanonBindingTests { public static void Run(Action<bool,string> assert){ var verified=new ArtifactVerificationViewModel{ExpectedHash=new string('a',64),ActualHash=new string('a',64)}; assert(verified.Matches,"exact-hash-binding"); verified.ActualHash=new string('b',64); assert(!verified.Matches,"hash-drift-visible"); } }
