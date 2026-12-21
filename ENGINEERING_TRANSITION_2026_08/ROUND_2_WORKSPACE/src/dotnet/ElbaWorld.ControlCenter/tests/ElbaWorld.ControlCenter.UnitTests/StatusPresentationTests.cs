using ElbaWorld.ControlCenter.Services.Presentation;
namespace ElbaWorld.ControlCenter.UnitTests;
public static class StatusPresentationTests { public static void Run(Action<bool,string> assert){ assert(!StatusPresentationPolicy.Present("UNKNOWN").EnablesCommands,"unknown-never-enables-command"); assert(StatusPresentationPolicy.Present("ALLOW").EnablesCommands,"explicit-allow-enables-command"); } }
