using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Presentation;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.Services;

public sealed class ControlPlaneFacade(IControlPlaneClient client, ICommandDraftProvider? commandDraftProvider = null) : IControlPlaneFacade
{
    private static readonly string[] LaneKinds =
    [
        "FOUNDATIONAL_CANON", "EXECUTION_ACTUAL", "CANON", "EHS_RESEARCH", "TRANCHE_REVIEW",
        "ENSEMBLE", "COUNTERFACTUAL", "BENCHMARK", "DIAGNOSTIC", "INTERVENTION_PROPOSAL",
    ];

    public string ConnectionState => client.IsConnected ? "CONNECTED" : "DEGRADED";
    public bool HasCommandSigningContext => commandDraftProvider?.IsAvailable == true;
    public TypedRef? SessionRef => client.SessionRef;
    public event EventHandler? ConnectionStateChanged
    {
        add => client.ConnectionStateChanged += value;
        remove => client.ConnectionStateChanged -= value;
    }

    public Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken) =>
        commandDraftProvider?.IsAvailable == true
            ? commandDraftProvider.PrepareAsync(request, cancellationToken)
            : Task.FromException<PreparedCommand>(new ProtocolException("COMMAND_SIGNING_CONTEXT_REQUIRED"));

    public async Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken) =>
        (await QueryAsync(
            new QueryInvocation(serviceId, operationId, snapshotToken, QuerySelection.Empty),
            cancellationToken)).State;

    public async Task<FunctionalPageProjection> QueryAsync(QueryInvocation invocation, CancellationToken cancellationToken)
    {
        if (invocation.Selection.Limit is < 1 or > 500) throw new ProtocolException("PAGE_LIMIT_INVALID");
        ControlResponseEnvelope response = await client.QueryAsync(
            invocation.ServiceId,
            invocation.OperationId,
            BuildQueryRequest(invocation),
            cancellationToken);
        JsonElement payload = response.Payload;
        if (payload.ValueKind != JsonValueKind.Object) throw new ProtocolException("RESPONSE_INVALID");

        string snapshot = String(payload, "snapshot_id") ?? response.SnapshotId;
        DateTimeOffset asOf = DateTimeOffset.TryParse(String(payload, "snapshot_as_of"), out DateTimeOffset parsed)
            ? parsed
            : DateTimeOffset.UnixEpoch;
        string status = String(payload, "status") ?? "UNKNOWN";
        bool partial = Boolean(payload, "partial");
        bool restricted = Boolean(payload, "restricted");
        bool stale = response.Staleness == "STALE" || status == "STALE";
        JsonElement[] itemElements = Array(payload, "items").Select(item => item.Clone()).ToArray();
        string[] items = itemElements.Select(item => item.GetRawText()).ToArray();
        string loadState = NormalizeLoadState(status, items.Length, partial, restricted, stale);
        var sourceRefs = response.SourceRefs.Concat(ParseRefs(payload, "source_refs")).Distinct().ToArray();
        var issues = ParseIssues(payload).ToList();
        if (loadState is not ("READY" or "EMPTY") && issues.Count == 0)
        {
            string reasonKey = String(payload, "reason_key") ?? ReasonFor(loadState);
            issues.Add(new(
                CodeFor(reasonKey),
                reasonKey,
                $"The {invocation.ServiceId} section is {loadState}; independently available sections remain readable.",
                loadState == "ERROR" ? "ERROR" : "WARNING",
                status,
                sourceRefs.FirstOrDefault(),
                null,
                loadState == "STALE" ? "REFRESH_SNAPSHOT" : "INSPECT_COMPONENT_EVIDENCE"));
        }
        string[] partialSections = partial || loadState == "PARTIAL" ? [invocation.ServiceId] : [];
        string[] restrictedSections = restricted || loadState == "RESTRICTED" ? [invocation.ServiceId] : [];
        string[] stalenessReasons = stale ? [String(payload, "reason_key") ?? "SNAPSHOT_STALE"] : [];
        var clocks = ParseClocks(payload);
        var frontiers = ParseFrontiers(payload);
        var state = new PageProjection(
            snapshot,
            asOf,
            loadState,
            stale,
            stalenessReasons,
            ParseLanes(frontiers),
            clocks,
            frontiers,
            ParsePermissions(payload),
            issues,
            items,
            sourceRefs,
            partialSections,
            restrictedSections,
            String(payload, "integrity_summary") ?? "NOT_EVALUATED",
            status);
        return StructuredProjectionFactory.FromElements(state, invocation, itemElements);
    }

    private static QueryRequest BuildQueryRequest(QueryInvocation invocation)
    {
        QuerySelection selection = invocation.Selection;
        var selectors = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        if (!string.IsNullOrWhiteSpace(selection.ObjectId))
        {
            selectors[invocation.SelectorKey] = JsonSerializer.SerializeToElement(selection.ObjectId);
            if (!string.Equals(invocation.SelectorKey, "object_id", StringComparison.Ordinal))
                selectors["object_id"] = JsonSerializer.SerializeToElement(selection.ObjectId);
        }
        if (!string.IsNullOrWhiteSpace(selection.RevisionId))
        {
            selectors["revision_id"] = JsonSerializer.SerializeToElement(selection.RevisionId);
            selectors["revision"] = JsonSerializer.SerializeToElement(selection.RevisionId);
        }
        if (!string.IsNullOrWhiteSpace(selection.Sha256)) selectors["sha256"] = JsonSerializer.SerializeToElement(selection.Sha256);
        if (!string.IsNullOrWhiteSpace(selection.Selector)) selectors["selector"] = JsonSerializer.SerializeToElement(selection.Selector);
        foreach ((string key, string value) in selection.Parameters.OrderBy(item => item.Key, StringComparer.Ordinal))
        {
            if (key is "snapshot_token" or "page" || selectors.ContainsKey(key)) continue;
            selectors[key] = JsonSerializer.SerializeToElement(value);
        }
        return new QueryRequest(
            invocation.SnapshotToken,
            new PageRequest(selection.Cursor, selection.Limit, selection.Sort, selection.Filter))
        {
            Selectors = selectors.Count == 0 ? null : selectors,
        };
    }

    public async Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken)
    {
        if (envelope.RequestedAction != $"CONTROL_COMMAND::{envelope.CommandType}")
            throw new ProtocolException("REQUESTED_ACTION_MISMATCH");
        if (CanonicalJson.Sha256(envelope.Parameters) != envelope.ParametersSha256)
            throw new ProtocolException("PARAMETERS_HASH_MISMATCH");
        ControlResponseEnvelope response = await client.CommandAsync(envelope.CommandType, envelope, cancellationToken);
        return ParseCommandResult(response.Payload);
    }

    private static string NormalizeLoadState(string status, int itemCount, bool partial, bool restricted, bool stale)
    {
        if (status == "ERROR") return "ERROR";
        if (stale) return "STALE";
        if (restricted && !partial) return "RESTRICTED";
        if (partial || status is "DEGRADED" or "UNAVAILABLE" or "UNKNOWN" or "CONFLICT") return "PARTIAL";
        if (status is "UNAUTHORIZED" or "RESTRICTED") return "RESTRICTED";
        if (status is "NOT_APPLICABLE" or "EMPTY") return "EMPTY";
        if (status is "READY" or "AVAILABLE") return itemCount == 0 ? "EMPTY" : "READY";
        return "PARTIAL";
    }

    private static string ReasonFor(string loadState) => loadState switch
    {
        "STALE" => "SNAPSHOT_STALE",
        "RESTRICTED" => "DATA_REDACTED",
        "ERROR" => "SERVICE_UNAVAILABLE",
        _ => "PARTIAL_DATA",
    };

    private static string CodeFor(string reasonKey) => reasonKey switch
    {
        "SNAPSHOT_STALE" => "EW-STATE-409-SNAPSHOT_STALE",
        "DATA_REDACTED" => "EW-AUTH-403-DATA_REDACTED",
        "SERVICE_UNAVAILABLE" => "EW-COMP-503-SERVICE_UNAVAILABLE",
        "UNKNOWN_STATE" => "EW-STATE-422-UNKNOWN_STATE",
        _ => "EW-COMP-503-PARTIAL",
    };

    private static IReadOnlyList<LaneProjection> ParseLanes(IReadOnlyList<StatusFrontierProjection> frontiers)
    {
        var mapped = frontiers.ToDictionary(item => item.Kind, StringComparer.Ordinal);
        return LaneKinds.Select(kind =>
        {
            if (!mapped.TryGetValue(kind, out StatusFrontierProjection? frontier))
                return new LaneProjection(kind, null, "UNKNOWN", "UNKNOWN", null, null, "NO_CONTRIBUTION", null);
            return new LaneProjection(
                frontier.Kind,
                frontier.Value,
                frontier.Status,
                "DECLARED_BY_SOURCE",
                frontier.EvidenceRefs.FirstOrDefault(),
                null,
                frontier.ReasonKey,
                frontier.AsOf);
        }).ToArray();
    }

    private static IReadOnlyList<HistoricalClockProjection> ParseClocks(JsonElement payload)
    {
        if (!payload.TryGetProperty("clocks", out JsonElement clocks) || clocks.ValueKind != JsonValueKind.Object) return [];
        var result = new List<HistoricalClockProjection>();
        foreach (JsonProperty property in clocks.EnumerateObject().OrderBy(item => item.Name, StringComparer.Ordinal))
        {
            JsonElement value = property.Value;
            result.Add(new(
                String(value, "kind") ?? property.Name,
                String(value, "value"),
                String(value, "precision") ?? "UNKNOWN",
                String(value, "status") ?? "UNKNOWN",
                Ref(value, "source_ref"),
                Ref(value, "authority_ref"),
                String(value, "unknown_reason")));
        }
        return result;
    }

    private static IReadOnlyList<StatusFrontierProjection> ParseFrontiers(JsonElement payload)
    {
        if (!payload.TryGetProperty("frontiers", out JsonElement frontiers) || frontiers.ValueKind != JsonValueKind.Object) return [];
        var result = new List<StatusFrontierProjection>();
        foreach (JsonProperty property in frontiers.EnumerateObject().OrderBy(item => item.Name, StringComparer.Ordinal))
        {
            JsonElement value = property.Value;
            result.Add(new(
                String(value, "kind") ?? property.Name,
                String(value, "value"),
                String(value, "status") ?? "UNKNOWN",
                Ref(value, "subject_ref"),
                ParseRefs(value, "evidence_refs"),
                String(value, "as_of"),
                String(value, "reason_key")));
        }
        return result;
    }

    private static IReadOnlyList<PermissionProjection> ParsePermissions(JsonElement payload)
    {
        var result = new List<PermissionProjection>();
        foreach (JsonElement permission in Array(payload, "permissions"))
        {
            string action = String(permission, "action") ?? String(permission, "requested_action") ?? string.Empty;
            string commandType = String(permission, "command_type")
                ?? (action.StartsWith("CONTROL_COMMAND::", StringComparison.Ordinal) ? action[17..] : string.Empty);
            if (string.IsNullOrWhiteSpace(commandType)) continue;
            string[] reasons = Array(permission, "reasons").Select(item => item.GetString() ?? "UNSPECIFIED").ToArray();
            result.Add(new(
                commandType,
                String(permission, "status") ?? String(permission, "decision") ?? "DENY",
                String(permission, "reason_key") ?? reasons.FirstOrDefault() ?? "UNSPECIFIED",
                Ref(permission, "principal_ref"),
                Ref(permission, "subject_ref"),
                Ref(permission, "permission_snapshot_ref"),
                ParseRefs(permission, "provenance_refs")));
        }
        return result;
    }

    private static IReadOnlyList<IssueProjection> ParseIssues(JsonElement payload)
    {
        var result = new List<IssueProjection>();
        foreach (JsonElement error in Array(payload, "errors"))
        {
            result.Add(new(
                String(error, "code") ?? "EW-COMP-503-PARTIAL",
                String(error, "reason_key") ?? "PARTIAL_DATA",
                String(error, "summary") ?? "A component reported an issue.",
                String(error, "severity") ?? "WARNING",
                String(error, "component"),
                Ref(error, "source_ref"),
                ParseRefs(error, "receipt_refs").FirstOrDefault(),
                Array(error, "allowed_next_actions").Select(item => item.GetString()).FirstOrDefault(item => item is not null)));
        }
        return result;
    }

    private static CommandResultProjection ParseCommandResult(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object) throw new ProtocolException("RESPONSE_INVALID");
        if (!payload.TryGetProperty("write_plan", out JsonElement writePlanElement)) throw new ProtocolException("RESPONSE_INVALID");
        JsonElement? writePlan = writePlanElement.ValueKind switch
        {
            JsonValueKind.Null => null,
            JsonValueKind.Object when writePlanElement.EnumerateObject().Any() => writePlanElement.Clone(),
            JsonValueKind.Array when writePlanElement.GetArrayLength() > 0 => writePlanElement.Clone(),
            _ => throw new ProtocolException("RESPONSE_INVALID"),
        };
        string? writePlanHash = String(payload, "write_plan_hash");
        if ((writePlan is null) != (writePlanHash is null)
            || writePlanHash is not null && (!IsSha256(writePlanHash) || CanonicalJson.Sha256(writePlan!.Value) != writePlanHash))
            throw new ProtocolException("RESPONSE_INVALID");
        TypedRef? auditReceipt = Ref(payload, "audit_receipt_ref");
        TypedRef? executor = Ref(payload, "executor_ref");
        string? startedAt = String(payload, "started_at");
        string? completedAt = String(payload, "completed_at");
        if (auditReceipt is null || executor is null || startedAt is null || completedAt is null)
            throw new ProtocolException("RESPONSE_INVALID");
        return new(
            String(payload, "command_id") ?? throw new ProtocolException("RESPONSE_INVALID"),
            String(payload, "correlation_id") ?? throw new ProtocolException("RESPONSE_INVALID"),
            String(payload, "status") ?? throw new ProtocolException("RESPONSE_INVALID"),
            String(payload, "outcome"),
            String(payload, "error_code"),
            Ref(payload, "validation_receipt_ref"),
            Ref(payload, "authorization_decision_ref"),
            Ref(payload, "execution_ref"),
            ParseRefs(payload, "committed_revision_refs"),
            auditReceipt,
            Array(payload, "changed_destinations").Select(item => item.GetString() ?? string.Empty).ToArray(),
            writePlan,
            writePlanHash,
            Ref(payload, "pre_state_ref"),
            Ref(payload, "post_state_ref"),
            startedAt,
            completedAt,
            executor);
    }

    private static bool IsSha256(string value) => value.Length == 64
        && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static string? String(JsonElement value, string property) =>
        value.ValueKind == JsonValueKind.Object
        && value.TryGetProperty(property, out JsonElement item)
        && item.ValueKind == JsonValueKind.String
            ? item.GetString()
            : null;

    private static bool Boolean(JsonElement value, string property) =>
        value.ValueKind == JsonValueKind.Object
        && value.TryGetProperty(property, out JsonElement item)
        && item.ValueKind == JsonValueKind.True;

    private static IEnumerable<JsonElement> Array(JsonElement value, string property) =>
        value.ValueKind == JsonValueKind.Object
        && value.TryGetProperty(property, out JsonElement item)
        && item.ValueKind == JsonValueKind.Array
            ? item.EnumerateArray().ToArray()
            : [];

    private static TypedRef? Ref(JsonElement value, string property)
    {
        if (value.ValueKind != JsonValueKind.Object
            || !value.TryGetProperty(property, out JsonElement reference)
            || reference.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined)
            return null;
        try { return reference.Deserialize<TypedRef>(ProtocolJson.Options); }
        catch (JsonException) { return null; }
    }

    private static IReadOnlyList<TypedRef> ParseRefs(JsonElement value, string property) =>
        Array(value, property)
            .Select(item =>
            {
                try { return item.Deserialize<TypedRef>(ProtocolJson.Options); }
                catch (JsonException) { return null; }
            })
            .Where(item => item is not null)
            .Cast<TypedRef>()
            .ToArray();

    public ValueTask DisposeAsync() => client.DisposeAsync();
}

public sealed class UnavailableControlPlaneFacade(string reasonKey) : IControlPlaneFacade
{
    private static readonly string[] LaneKinds =
    [
        "FOUNDATIONAL_CANON", "EXECUTION_ACTUAL", "CANON", "EHS_RESEARCH", "TRANCHE_REVIEW",
        "ENSEMBLE", "COUNTERFACTUAL", "BENCHMARK", "DIAGNOSTIC", "INTERVENTION_PROPOSAL",
    ];

    public string ConnectionState => "DEGRADED";
    public bool HasCommandSigningContext => false;
    public TypedRef? SessionRef => null;
    public event EventHandler? ConnectionStateChanged { add { } remove { } }
    public Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken) =>
        Task.FromResult(new PageProjection(
            snapshotToken,
            DateTimeOffset.UnixEpoch,
            "PARTIAL",
            false,
            [],
            LaneKinds.Select(kind => new LaneProjection(kind, null, "UNKNOWN", "UNKNOWN", null, null, "CONTROL_PLANE_UNAVAILABLE", null)).ToArray(),
            [],
            [],
            [],
            [new("EW-COMP-503-SERVICE_UNAVAILABLE", "SERVICE_UNAVAILABLE", "Control-plane connection is unavailable; independent cached content remains readable and command paths are disabled.", "WARNING", reasonKey, null, null, "INSPECT_COMPONENT_EVIDENCE")],
            [],
            [],
            [serviceId],
            [],
            "NOT_EVALUATED",
            "DEGRADED"));
    public Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken) =>
        Task.FromException<PreparedCommand>(new ProtocolException("COMMAND_SIGNING_CONTEXT_REQUIRED"));
    public Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken) => throw new ProtocolException("CONTROL_PLANE_UNAVAILABLE");
    public ValueTask DisposeAsync() => ValueTask.CompletedTask;
}
