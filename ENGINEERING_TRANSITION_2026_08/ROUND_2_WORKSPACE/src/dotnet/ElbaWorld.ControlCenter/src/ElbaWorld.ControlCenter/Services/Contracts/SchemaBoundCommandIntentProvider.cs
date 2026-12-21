using System.Text.Json;
using System.IO;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.Services.Contracts;

public sealed record CommandIntentDescriptor(
    string SchemaId,
    string ParameterTemplateJson,
    IReadOnlyList<string> ExactTopLevelFields);

/// <summary>
/// Closed GUI intent shapes derived from the canonical WP15 gateway inputs.
/// The provider validates user-selected material before an external signer is
/// called; it does not add identifiers, references, parameters, or authority.
/// </summary>
public static class SchemaBoundCommandIntentProvider
{
    private static readonly string RefTemplate =
        "{\"ref_type\":\"object\",\"object_id\":\"\",\"revision_id\":\"\",\"sha256\":\"\",\"schema_sha256\":null,\"artifact_path_hint\":null,\"valid_time\":null,\"selector\":null}";
    private static readonly string[] ProposalFields =
    [
        "proposal_id", "revision", "previous_revision_ref", "proposal_kind", "status", "creator_ref", "created_at",
        "base_snapshot_ref", "target_subject_refs", "proposed_valid_time", "input_refs", "rationale", "uncertainty_refs",
        "payload", "payload_sha256", "proposal_permission_ref", "provenance_refs",
    ];
    private static readonly string[] EhsFields =
    [
        "object_kind", "object_id", "revision", "canonical_object", "canonical_object_sha256", "predecessor_ref",
        "permission_snapshot_ref", "authority_ref",
    ];
    private static readonly HashSet<string> ExportCommands =
    [
        "status_evidence.export", "review_bundle.export", "branch_comparison.export", "authority_evidence.export",
        "provenance_graph.export", "audit_bundle.export", "diagnostics_bundle.export",
    ];
    private static readonly IReadOnlyDictionary<string, string> EhsKinds = new Dictionary<string, string>(StringComparer.Ordinal)
    {
        ["observation.create"] = "observation-binding", ["observation.revise"] = "observation-binding",
        ["evidence_admission.validate"] = "evidence-admission", ["evidence_admission.commit"] = "evidence-admission",
        ["research_charter.create_draft"] = "research-charter", ["research_charter.revise"] = "research-charter",
        ["research_question.create_draft"] = "research-question", ["research_question.revise"] = "research-question",
        ["research_question.decompose"] = "research-question", ["research_question.transition"] = "research-question",
        ["activity_plan.create_draft"] = "activity-plan", ["activity_plan.revise"] = "activity-plan",
        ["activity_plan.validate"] = "activity-plan", ["agent_activity.submit"] = "agent-run",
        ["citation.create_draft"] = "citation", ["citation.revise"] = "citation", ["citation.validate_binding"] = "citation",
        ["hypothesis.create_draft"] = "hypothesis", ["hypothesis.revise"] = "hypothesis",
        ["claim.create_draft"] = "claim", ["claim.revise"] = "claim",
        ["claim_evidence_link.create"] = "claim-evidence-link", ["claim_evidence_link.revise"] = "claim-evidence-link",
        ["causal_explanation.create_draft"] = "causal-explanation", ["causal_explanation.revise"] = "causal-explanation",
        ["counterfactual_comparison.create_draft"] = "counterfactual-comparison", ["counterfactual_comparison.revise"] = "counterfactual-comparison",
        ["review_submission.seal"] = "review-submission", ["review_submission.reseal_after_revision"] = "review-submission",
        ["independence_assessment.request"] = "independence-assessment", ["review_assignment.evaluate"] = "independence-assessment",
        ["review_assignment.commit"] = "review-assignment", ["review_report.submit"] = "review-report",
        ["adjudication.record"] = "adjudication", ["synthesis.create_draft"] = "synthesis", ["synthesis.revise"] = "synthesis",
        ["revision.create_draft"] = "revision", ["revision.validate"] = "revision",
        ["dependency_impact.preview"] = "revision-impact", ["dependency_impact.record"] = "revision-impact",
        ["product.create_revision"] = "historiographical-product", ["product.request_publication"] = "historiographical-product",
        ["product.publish"] = "historiographical-product", ["product.suspend"] = "historiographical-product",
    };

    public static CommandIntentDescriptor Describe(string commandType)
    {
        if (ExportCommands.Contains(commandType))
            return new("urn:elba:control-intent:artifact-export:v1", "{\"payload\":{},\"payload_sha256\":\"\",\"destination\":\"\"}", ["payload", "payload_sha256", "destination"]);
        if (commandType is "resolution_proposal.create" or "resolution_proposal.revise" or "entity_change_proposal.create" or "entity_change_proposal.revise" or "branch_proposal.create" or "branch_proposal.revise")
            return new("https://schemas.elba.world/v3/proposal/proposal-envelope.schema.json", ProposalTemplate(commandType), ProposalFields);
        if (commandType is "world_execution.preflight" or "world_execution.start")
            return new("urn:elba:control-intent:successor-tranche-admission:v1", AdmissionTemplate(), ["admission"]);
        if (commandType == "world_execution.cancel_safe_boundary")
            return new("urn:elba:control-intent:execution-cancel-safe-boundary:v1", $"{{\"execution_ref\":{RefTemplate}}}", ["execution_ref"]);
        if (commandType is "legacy_run_package.validate" or "legacy_tranche_package.validate")
            return new("urn:elba:control-intent:legacy-package-validation:v1", "{\"package\":{\"payload\":{},\"payload_sha256\":\"\"}}", ["package"]);
        if (commandType is "legacy_hws_run.request" or "legacy_tranche.request" or "legacy_hws_stop_safe_boundary.request")
            return new("urn:elba:control-intent:legacy-gateway-request:v1", $"{{\"controller_ref\":{RefTemplate}}}", ["controller_ref"]);
        if (commandType is "governance_package.validate" or "governance_package.commit")
            return new("urn:elba:control-intent:governance-package:v1", "{\"package\":{\"records\":[],\"authority_envelope\":{}}}", ["package"]);
        if (commandType is "canon_delivery.validate" or "canon_delivery.commit")
            return new(
                "urn:elba:control-intent:canon-delivery:v2",
                "{\"package\":{\"members\":[]},\"expected_package_sha256\":\"\",\"authority_envelope\":{}}",
                ["package", "expected_package_sha256", "authority_envelope"]);
        if (EhsKinds.TryGetValue(commandType, out string? objectKind))
            return new("urn:elba:control-intent:ehs-typed-command:v1", EhsTemplate(objectKind), EhsFields);
        throw new ProtocolException("COMMAND_INTENT_ROUTE_NOT_SUPPORTED");
    }

    public static bool TryValidate(
        string commandType,
        JsonElement parameters,
        TypedRef permissionSnapshotRef,
        string expectedSnapshotId,
        out string reason)
    {
        reason = "INTENT_VALID";
        if (parameters.ValueKind != JsonValueKind.Object) return Fail("PARAMETERS_OBJECT_REQUIRED", out reason);
        CommandIntentDescriptor descriptor = Describe(commandType);
        string[] fields = parameters.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
        if (!fields.SequenceEqual(descriptor.ExactTopLevelFields.Order(StringComparer.Ordinal)))
            return Fail("INTENT_FIELDS_MISMATCH", out reason);

        if (ExportCommands.Contains(commandType))
        {
            if (!ValidateDigestPair(parameters, "payload", "payload_sha256", out reason)) return false;
            string? destination = String(parameters, "destination");
            if (string.IsNullOrWhiteSpace(destination)) return Fail("EXPORT_DESTINATION_REQUIRED", out reason);
            string resolved;
            try { resolved = Path.GetFullPath(destination); }
            catch (Exception exception) when (exception is ArgumentException or NotSupportedException or PathTooLongException)
            { return Fail("EXPORT_DESTINATION_INVALID", out reason); }
            string allowed = Path.GetFullPath(Path.Combine(Path.GetTempPath(), "ELBA_WORLD", "ControlCenterV3", "exports"))
                .TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
            if (!resolved.StartsWith(allowed, StringComparison.OrdinalIgnoreCase))
                return Fail("EXPORT_DESTINATION_OUTSIDE_GUI_BOUNDARY", out reason);
            return true;
        }
        if (commandType.Contains("_proposal.", StringComparison.Ordinal) || commandType.StartsWith("branch_proposal.", StringComparison.Ordinal))
        {
            if (!ValidateDigestPair(parameters, "payload", "payload_sha256", out reason)) return false;
            string expectedKind = commandType.StartsWith("resolution_", StringComparison.Ordinal) ? "RESOLUTION_CHANGE"
                : commandType.StartsWith("entity_", StringComparison.Ordinal) ? "ENTITY_CHANGE" : "BRANCH_INTERVENTION";
            if (String(parameters, "proposal_kind") != expectedKind) return Fail("PROPOSAL_KIND_MISMATCH", out reason);
            if (!TryRef(parameters, "proposal_permission_ref", out TypedRef? permission) || !SameRef(permission!, permissionSnapshotRef))
                return Fail("PROPOSAL_PERMISSION_MISMATCH", out reason);
            // WP15 ProposalGateway binds base_snapshot_ref.sha256 to the
            // reducer's content-addressed snapshot_id. This is an exact
            // canonical contract, not a conversion of an opaque identifier.
            if (!TryRef(parameters, "base_snapshot_ref", out TypedRef? snapshot) || snapshot!.Sha256 != expectedSnapshotId)
                return Fail("PROPOSAL_SNAPSHOT_MISMATCH", out reason);
            return true;
        }
        if (descriptor.SchemaId == "urn:elba:control-intent:ehs-typed-command:v1")
        {
            if (!ValidateDigestPair(parameters, "canonical_object", "canonical_object_sha256", out reason)) return false;
            if (!EhsKinds.TryGetValue(commandType, out string? expectedKind) || String(parameters, "object_kind") != expectedKind)
                return Fail("EHS_OBJECT_KIND_MISMATCH", out reason);
            if (!parameters.TryGetProperty("revision", out JsonElement revision) || !revision.TryGetInt32(out int revisionValue) || revisionValue < 1)
                return Fail("EHS_REVISION_INVALID", out reason);
            if (!TryRef(parameters, "permission_snapshot_ref", out TypedRef? permission) || !SameRef(permission!, permissionSnapshotRef))
                return Fail("EHS_PERMISSION_MISMATCH", out reason);
            return true;
        }
        if (commandType is "world_execution.preflight" or "world_execution.start")
        {
            if (!parameters.TryGetProperty("admission", out JsonElement admission) || admission.ValueKind != JsonValueKind.Object)
                return Fail("ADMISSION_OBJECT_REQUIRED", out reason);
            string[] expected = ["branch_ref", "controller_runtime_ref", "execution_authority_ref", "input_checkpoint_ref", "run_profile_ref", "simulation_qualification_ref"];
            string[] actual = admission.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
            if (!actual.SequenceEqual(expected)) return Fail("ADMISSION_FIELDS_MISMATCH", out reason);
            foreach (string name in expected)
                if (!TryRef(admission, name, out _)) return Fail("ADMISSION_REF_INVALID", out reason);
            return true;
        }
        if (commandType is "legacy_run_package.validate" or "legacy_tranche_package.validate")
        {
            if (!parameters.TryGetProperty("package", out JsonElement package) || package.ValueKind != JsonValueKind.Object)
                return Fail("PACKAGE_OBJECT_REQUIRED", out reason);
            return ValidateDigestPair(package, "payload", "payload_sha256", out reason);
        }
        if (commandType is "governance_package.validate" or "governance_package.commit")
            return parameters.TryGetProperty("package", out JsonElement governancePackage)
                && ValidateGovernancePackage(governancePackage, out reason);
        if (commandType is "canon_delivery.validate" or "canon_delivery.commit")
        {
            if (!parameters.TryGetProperty("package", out JsonElement canonPackage)
                || !ValidateCanonPackage(canonPackage, out reason)
                || !parameters.TryGetProperty("authority_envelope", out JsonElement authority)
                || authority.ValueKind != JsonValueKind.Object
                || !authority.EnumerateObject().Any())
                return Fail("CANON_CALLER_MATERIAL_INVALID", out reason);
            string? expectedPackage = String(parameters, "expected_package_sha256");
            return IsSha256(expectedPackage) && expectedPackage == CanonicalJson.Sha256(canonPackage)
                || Fail("CANON_PACKAGE_BINDING_INVALID", out reason);
        }
        if (commandType == "world_execution.cancel_safe_boundary") return TryRef(parameters, "execution_ref", out _) || Fail("EXECUTION_REF_INVALID", out reason);
        if (commandType.StartsWith("legacy_", StringComparison.Ordinal)) return TryRef(parameters, "controller_ref", out _) || Fail("CONTROLLER_REF_INVALID", out reason);
        return EhsKinds.ContainsKey(commandType) || Fail("COMMAND_INTENT_ROUTE_NOT_SUPPORTED", out reason);
    }

    private static string AdmissionTemplate()
    {
        string[] names = ["execution_authority_ref", "controller_runtime_ref", "simulation_qualification_ref", "branch_ref", "run_profile_ref", "input_checkpoint_ref"];
        return "{\"admission\":{" + string.Join(',', names.Select(name => $"\"{name}\":{RefTemplate}")) + "}}";
    }

    private static string EhsTemplate(string objectKind)
    {
        return $"{{\"object_kind\":\"{objectKind}\",\"object_id\":\"\",\"revision\":1,\"canonical_object\":{{}},\"canonical_object_sha256\":\"\",\"predecessor_ref\":null,\"permission_snapshot_ref\":{RefTemplate},\"authority_ref\":{RefTemplate}}}";
    }

    private static string ProposalTemplate(string commandType)
    {
        string kind = commandType.StartsWith("resolution_", StringComparison.Ordinal) ? "RESOLUTION_CHANGE"
            : commandType.StartsWith("entity_", StringComparison.Ordinal) ? "ENTITY_CHANGE" : "BRANCH_INTERVENTION";
        return $"{{\"proposal_id\":\"\",\"revision\":1,\"previous_revision_ref\":null,\"proposal_kind\":\"{kind}\",\"status\":\"DRAFT\",\"creator_ref\":{RefTemplate},\"created_at\":\"\",\"base_snapshot_ref\":{RefTemplate},\"target_subject_refs\":[],\"proposed_valid_time\":null,\"input_refs\":[],\"rationale\":\"\",\"uncertainty_refs\":[],\"payload\":{{}},\"payload_sha256\":\"\",\"proposal_permission_ref\":{RefTemplate},\"provenance_refs\":[]}}";
    }

    private static bool ValidateDigestPair(JsonElement value, string payloadName, string digestName, out string reason)
    {
        reason = "INTENT_VALID";
        if (!value.TryGetProperty(payloadName, out JsonElement payload) || payload.ValueKind != JsonValueKind.Object)
            return Fail("CANONICAL_PAYLOAD_REQUIRED", out reason);
        string? digest = String(value, digestName);
        return digest is not null && digest == CanonicalJson.Sha256(payload) || Fail("CANONICAL_PAYLOAD_HASH_MISMATCH", out reason);
    }

    private static bool ValidateGovernancePackage(JsonElement package, out string reason)
    {
        reason = "INTENT_VALID";
        if (package.ValueKind != JsonValueKind.Object) return Fail("PACKAGE_OBJECT_REQUIRED", out reason);
        string[] fields = package.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
        if (!fields.SequenceEqual(new[] { "authority_envelope", "records" })) return Fail("GOVERNANCE_PACKAGE_FIELDS_MISMATCH", out reason);
        return package.GetProperty("records").ValueKind == JsonValueKind.Array && package.GetProperty("records").GetArrayLength() > 0
            && package.GetProperty("authority_envelope").ValueKind == JsonValueKind.Object && package.GetProperty("authority_envelope").EnumerateObject().Any()
            || Fail("GOVERNANCE_PACKAGE_MATERIAL_INVALID", out reason);
    }

    private static bool ValidateCanonPackage(JsonElement package, out string reason)
    {
        reason = "INTENT_VALID";
        if (package.ValueKind != JsonValueKind.Object || !package.TryGetProperty("members", out JsonElement members)
            || members.ValueKind != JsonValueKind.Array || members.GetArrayLength() == 0) return Fail("CANON_PACKAGE_MEMBERS_REQUIRED", out reason);
        foreach (JsonElement member in members.EnumerateArray())
        {
            if (member.ValueKind != JsonValueKind.Object || !member.TryGetProperty("content", out JsonElement content)
                || String(member, "sha256") != CanonicalJson.Sha256(content)) return Fail("CANON_PACKAGE_MEMBER_HASH_MISMATCH", out reason);
        }
        return true;
    }

    private static bool TryRef(JsonElement value, string property, out TypedRef? reference)
    {
        reference = null;
        if (!value.TryGetProperty(property, out JsonElement element) || element.ValueKind != JsonValueKind.Object) return false;
        try { reference = element.Deserialize<TypedRef>(ProtocolJson.Options); }
        catch (JsonException) { return false; }
        return reference is not null && reference.RefType == "object" && !string.IsNullOrWhiteSpace(reference.ObjectId)
            && !string.IsNullOrWhiteSpace(reference.RevisionId) && IsSha256(reference.Sha256);
    }

    private static bool SameRef(TypedRef left, TypedRef right) =>
        left.RefType == right.RefType && left.ObjectId == right.ObjectId && left.RevisionId == right.RevisionId
        && string.Equals(left.Sha256, right.Sha256, StringComparison.OrdinalIgnoreCase);

    private static string? String(JsonElement value, string name) =>
        value.TryGetProperty(name, out JsonElement item) && item.ValueKind == JsonValueKind.String ? item.GetString() : null;
    private static bool IsSha256(string? value) => value is { Length: 64 } && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');
    private static bool Fail(string value, out string reason) { reason = value; return false; }
}
