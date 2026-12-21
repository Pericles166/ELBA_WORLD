using ElbaWorld.ControlCenter.Services.Navigation;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface INavigationService { DeepLink Resolve(string deepLink); }
