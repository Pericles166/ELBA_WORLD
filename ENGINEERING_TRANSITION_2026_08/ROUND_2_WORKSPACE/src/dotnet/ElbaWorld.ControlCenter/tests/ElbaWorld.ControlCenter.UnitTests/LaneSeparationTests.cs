using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Shell;
namespace ElbaWorld.ControlCenter.UnitTests;
public static class LaneSeparationTests { public static void Run(Action<bool,string> assert){ var nav=NavigationRegistry.Create(new UnavailableControlPlaneFacade("TEST")); assert(nav.Count==12,"twelve-navigation-pages-exact"); assert(nav.All(item=>!item.Page.GetType().GetProperties().Any(property=>property.Name=="CurrentMonth")),"no-current-month-viewmodel"); } }
