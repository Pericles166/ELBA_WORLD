using System.Text.Json;
using ElbaWorld.ControlCenter.Services.Transport;

static string FindWorkspace()
{
    DirectoryInfo? current = new(Directory.GetCurrentDirectory());
    while (current is not null)
    {
        if (File.Exists(Path.Combine(current.FullName, "contracts", "v3", "protocol", "route-catalog.json"))) return current.FullName;
        current = current.Parent;
    }
    throw new DirectoryNotFoundException("Round-2 workspace not found.");
}
static void Assert(bool value, string name) { if (!value) throw new InvalidOperationException($"FAIL: {name}"); Console.WriteLine($"PASS: {name}"); }

string workspace = FindWorkspace();
string catalogPath = Path.Combine(workspace, "contracts", "v3", "protocol", "route-catalog.json");
var routes = ClientRouteCatalog.Load(catalogPath);
Assert(routes.Query("project-status-aggregator", "GetSnapshot").Path == "/api/v3/query/project-status-aggregator/get-snapshot", "query-route-catalog-consumed");
Assert(routes.Command("world_execution.start").Path == "/api/v3/commands/world_execution.start", "command-route-catalog-consumed");
Assert(routes.Sha256.Length == 64, "route-catalog-content-bound");
using JsonDocument document = JsonDocument.Parse(File.ReadAllBytes(catalogPath));
Assert(document.RootElement.GetProperty("query_count").GetInt32() == 81, "query-count-81");
Assert(document.RootElement.GetProperty("command_count").GetInt32() == 69, "command-count-69");
await ElbaWorld.ControlCenter.ContractTests.TransportProtocolTests.Run(Assert);
await ElbaWorld.ControlCenter.ContractTests.PackagedBootstrapSecurityTests.Run(Assert);
ElbaWorld.ControlCenter.ContractTests.GeneratedContractTests.Run(Assert, workspace);
ElbaWorld.ControlCenter.ContractTests.CommandIntentContractTests.Run(Assert, routes);
Console.WriteLine("CONTRACT TEST HARNESS PASSED");
