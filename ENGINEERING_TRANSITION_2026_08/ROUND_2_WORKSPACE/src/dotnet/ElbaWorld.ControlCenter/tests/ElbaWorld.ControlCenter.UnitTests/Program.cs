using System.Text.Json;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Shell;
using ElbaWorld.ControlCenter.ViewModels.Dialogs;

static void Assert(bool value, string name)
{
    if (!value) throw new InvalidOperationException($"FAIL: {name}");
    Console.WriteLine($"PASS: {name}");
}

JsonElement left = JsonSerializer.SerializeToElement(new Dictionary<string, object> { ["z"] = 1, ["a"] = 2 });
JsonElement right = JsonDocument.Parse("{\"a\":2,\"z\":1}").RootElement;
Assert(CanonicalJson.Sha256(left) == CanonicalJson.Sha256(right), "canonical-json-order-independent");

var navigation = NavigationRegistry.Create(new UnavailableControlPlaneFacade("TEST"));
Assert(navigation.Count == 12, "twelve-navigation-pages");
Assert(navigation.Select(item => item.Route).Distinct().Count() == 12, "navigation-routes-unique");

var confirmation = new CommandConfirmationViewModel
{
    Action = "world_execution.preflight", Target = "world:test", Authority = "grant:test",
    WritePlanHash = new string('a', 64), RollbackSemantics = "zero-write", IsAuthorized = true
};
Assert(confirmation.CanConfirm, "authorized-confirmation-exact-write-plan");
Assert(!new CommandConfirmationViewModel { Action = "x", Target = "y", Authority = "", WritePlanHash = "", RollbackSemantics = "", IsAuthorized = false }.CanConfirm, "unauthorized-confirmation-disabled");

ElbaWorld.ControlCenter.UnitTests.StatusPresentationTests.Run(Assert);
ElbaWorld.ControlCenter.UnitTests.LaneSeparationTests.Run(Assert);
ElbaWorld.ControlCenter.UnitTests.CommandGateTests.Run(Assert);
ElbaWorld.ControlCenter.UnitTests.CanonBindingTests.Run(Assert);
await ElbaWorld.ControlCenter.UnitTests.ViewModelStateTests.Run(Assert);
await ElbaWorld.ControlCenter.UnitTests.CommandWorkflowTests.Run(Assert);
await ElbaWorld.ControlCenter.UnitTests.FunctionalGuiWorkflowTests.Run(Assert);

Console.WriteLine("UNIT TEST HARNESS PASSED");
