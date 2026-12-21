using ElbaWorld.ControlCenter.Services.Transport;
namespace ElbaWorld.ControlCenter.IntegrationTests;
public static class ControlPlaneIntegrationTests { public static void Run(Action<bool,string> assert,ClientRouteCatalog routes){ assert(routes.Query("project-status-aggregator","GetSnapshot").Method=="GET","status-query-route-bound"); assert(routes.Command("world_execution.preflight").Method=="POST","preflight-command-route-bound"); } }
