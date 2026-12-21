using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.ViewModels;

namespace ElbaWorld.ControlCenter.ContractTests;

public static class CommandIntentContractTests
{
    public static void Run(Action<bool, string> assert, ClientRouteCatalog routes)
    {
        string[] commands = routes.Capabilities.Where(value => value.StartsWith("command:", StringComparison.Ordinal))
            .Select(value => value[8..]).Order(StringComparer.Ordinal).ToArray();
        assert(commands.Length == 69 && commands.All(command => SchemaBoundCommandIntentProvider.Describe(command).ExactTopLevelFields.Count > 0),
            "all-sixty-nine-command-routes-have-closed-intent-descriptors");
        assert(ControlCenterQueryMap.Union.Count == 81 && ControlCenterQueryMap.Union.All(query => routes.Query(query.ServiceId, query.OperationId).Method == "GET"),
            "all-eighty-one-query-routes-are-reachable-from-principal-view-workflows");

        bool unknownRejected = false;
        try { _ = SchemaBoundCommandIntentProvider.Describe("unknown.command"); }
        catch (ProtocolException exception) { unknownRejected = exception.ReasonKey == "COMMAND_INTENT_ROUTE_NOT_SUPPORTED"; }
        assert(unknownRejected, "unknown-command-intent-fails-closed");

        var expectedSpecialKinds = new Dictionary<string, string>
        {
            ["agent_activity.submit"] = "agent-run",
            ["review_assignment.evaluate"] = "independence-assessment",
            ["dependency_impact.preview"] = "revision-impact",
            ["product.publish"] = "historiographical-product",
        };
        assert(expectedSpecialKinds.All(pair => JsonDocument.Parse(SchemaBoundCommandIntentProvider.Describe(pair.Key).ParameterTemplateJson)
            .RootElement.GetProperty("object_kind").GetString() == pair.Value), "ehs-command-object-kind-map-matches-canonical-gateway-special-cases");

        TypedRef permission = TypedRef.Object("urn:elba:test:permission", "1", new string('a', 64));
        using JsonDocument objectDoc = JsonDocument.Parse("{\"value\":1}");
        string objectHash = CanonicalJson.Sha256(objectDoc.RootElement);
        JsonElement validEhs = JsonSerializer.SerializeToElement(new
        {
            object_kind = "agent-run", object_id = "agent-run-1", revision = 1,
            canonical_object = objectDoc.RootElement, canonical_object_sha256 = objectHash,
            predecessor_ref = (object?)null, permission_snapshot_ref = permission, authority_ref = permission,
        }, WireOptions);
        assert(SchemaBoundCommandIntentProvider.TryValidate("agent_activity.submit", validEhs, permission, new string('b', 64), out _),
            "ehs-schema-bound-intent-validates");
        JsonElement wrongKind = JsonSerializer.SerializeToElement(new
        {
            object_kind = "agent-activity", object_id = "agent-run-1", revision = 1,
            canonical_object = objectDoc.RootElement, canonical_object_sha256 = objectHash,
            predecessor_ref = (object?)null, permission_snapshot_ref = permission, authority_ref = permission,
        }, WireOptions);
        assert(!SchemaBoundCommandIntentProvider.TryValidate("agent_activity.submit", wrongKind, permission, new string('b', 64), out string ehsReason)
            && ehsReason == "EHS_OBJECT_KIND_MISMATCH", "ehs-material-kind-mutation-fails-closed");

        string exportDestination = Path.Combine(Path.GetTempPath(), "ELBA_WORLD", "ControlCenterV3", "exports", "review.json");
        JsonElement validExport = JsonSerializer.SerializeToElement(new { payload = new { value = 1 }, payload_sha256 = objectHash, destination = exportDestination });
        assert(SchemaBoundCommandIntentProvider.TryValidate("review_bundle.export", validExport, permission, new string('b', 64), out _),
            "export-intent-is-content-hash-and-gui-boundary-bound");
        JsonElement outsideExport = JsonSerializer.SerializeToElement(new { payload = new { value = 1 }, payload_sha256 = objectHash, destination = Path.Combine(Path.GetPathRoot(Path.GetTempPath())!, "outside.json") });
        assert(!SchemaBoundCommandIntentProvider.TryValidate("review_bundle.export", outsideExport, permission, new string('b', 64), out string exportReason)
            && exportReason == "EXPORT_DESTINATION_OUTSIDE_GUI_BOUNDARY", "export-destination-boundary-mutation-fails-closed");

        JsonElement memberContent = JsonSerializer.SerializeToElement(new { record = 1 });
        JsonElement package = JsonSerializer.SerializeToElement(new { members = new[] { new { kind = "CANON_HISTORICAL_CONTENT", relative_path = "candidate.json", content = memberContent, sha256 = CanonicalJson.Sha256(memberContent) } } });
        string packageHash = CanonicalJson.Sha256(package);
        JsonElement canonValidate = JsonSerializer.SerializeToElement(new { package, expected_package_sha256 = packageHash, authority_envelope = new { envelope_id = "external" } });
        JsonElement canonCommit = JsonSerializer.SerializeToElement(new { package, expected_package_sha256 = packageHash, authority_envelope = new { envelope_id = "external" } });
        assert(SchemaBoundCommandIntentProvider.TryValidate("canon_delivery.validate", canonValidate, permission, new string('b', 64), out _)
            && SchemaBoundCommandIntentProvider.TryValidate("canon_delivery.commit", canonCommit, permission, new string('b', 64), out _)
            && CanonicalJson.Sha256(canonValidate) == CanonicalJson.Sha256(canonCommit),
            "canon-validate-and-commit-share-exact-caller-material");
        assert(!canonCommit.TryGetProperty("validation", out _), "canon-commit-does-not-accept-caller-validation-object");
        JsonElement alteredCanon = JsonSerializer.SerializeToElement(new { package, expected_package_sha256 = new string('d', 64), authority_envelope = new { envelope_id = "external" } });
        assert(!SchemaBoundCommandIntentProvider.TryValidate("canon_delivery.commit", alteredCanon, permission, new string('b', 64), out string canonReason)
            && canonReason == "CANON_PACKAGE_BINDING_INVALID", "canon-package-binding-mutation-fails-closed");
    }

    private static readonly JsonSerializerOptions WireOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
}
