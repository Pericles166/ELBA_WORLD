using System.Reflection;
using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Contracts;

namespace ElbaWorld.ControlCenter.ContractTests;

public static class GeneratedContractTests
{
    public static void Run(Action<bool, string> assert, string workspace)
    {
        var methods = typeof(IEhsQueryService).GetMethods().Select(method => method.Name).ToHashSet();
        assert(methods.Contains("QueryObservations") && methods.Contains("QueryProducts") && methods.Contains("QueryHarmRepresentations"), "complete-ehs-contract-surface");
        assert(typeof(IEhsQueryService).GetMethods().All(method => method.ReturnType == typeof(Task<ControlResponseEnvelope>)), "typed-ehs-response-contracts");

        var reference = TypedRef.Object("urn:elba:test:object", "1", new string('a', 64));
        JsonElement wire = JsonSerializer.SerializeToElement(reference);
        string[] exactFields = ["ref_type", "object_id", "revision_id", "sha256", "schema_sha256", "artifact_path_hint", "valid_time", "selector"];
        assert(wire.EnumerateObject().Select(item => item.Name).Order().SequenceEqual(exactFields.Order()), "typed-ref-exact-canonical-wire-shape");
        assert(!wire.TryGetProperty("type", out _) && !wire.TryGetProperty("id", out _) && !wire.TryGetProperty("revision", out _), "legacy-ref-aliases-not-serialized");

        string root = Path.Combine(workspace, "src", "dotnet", "ElbaWorld.ControlCenter", "src", "ElbaWorld.ControlCenter");
        string[] coordinatorFiles = Directory.GetFiles(Path.Combine(root, "ViewModels"), "*.cs", SearchOption.AllDirectories);
        string[] forbidden = ["System.IO", "File.", "Directory.", "System.Diagnostics", "Process."];
        assert(coordinatorFiles.All(path => forbidden.All(token => !File.ReadAllText(path).Contains(token, StringComparison.Ordinal))), "viewmodels-use-typed-services-with-no-file-or-process-domain-parsing");

        string[] serviceContracts = Directory.GetFiles(Path.Combine(root, "Services", "Contracts"), "*.cs");
        assert(serviceContracts.All(path => !File.ReadAllText(path).Contains("JsonDocument", StringComparison.Ordinal)), "typed-service-contracts-no-raw-json-document");
    }
}
