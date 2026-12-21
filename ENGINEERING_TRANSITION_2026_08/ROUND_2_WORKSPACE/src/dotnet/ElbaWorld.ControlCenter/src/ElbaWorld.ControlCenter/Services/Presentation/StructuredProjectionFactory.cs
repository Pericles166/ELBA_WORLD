using System.Text.Json;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.Services.Presentation;

public static class StructuredProjectionFactory
{
    private static readonly string[] IdentityFields =
    [
        "object_id", "entity_id", "event_id", "process_id", "branch_id", "proposal_id", "world_id",
        "source_id", "access_event_id", "observation_id", "question_id", "activity_plan_id", "agent_run_id",
        "evidence_item_id", "citation_id", "claim_id", "link_id", "explanation_id", "comparison_id",
        "submission_id", "assessment_id", "synthesis_id", "product_id", "qualification_id", "artifact_id",
        "component_id", "run_id", "tranche_id", "id", "identity",
    ];

    private static readonly string[] RevisionFields = ["revision_id", "revision", "version"];
    private static readonly string[] HashFields = ["sha256", "content_sha256", "content_hash", "artifact_sha256"];
    private static readonly string[] SummaryFields = ["title", "name", "label", "summary", "description"];
    private static readonly string[] StatusFields = ["status", "state", "decision", "resolution"];

    public static FunctionalPageProjection FromLegacy(PageProjection state, QueryInvocation invocation)
    {
        var elements = new List<JsonElement>();
        foreach (string raw in state.Items)
        {
            try
            {
                using JsonDocument document = JsonDocument.Parse(raw);
                elements.Add(document.RootElement.Clone());
            }
            catch (JsonException)
            {
                elements.Add(JsonSerializer.SerializeToElement(raw));
            }
        }
        return FromElements(state, invocation, elements);
    }

    public static FunctionalPageProjection FromElements(
        PageProjection state,
        QueryInvocation invocation,
        IReadOnlyList<JsonElement> elements)
    {
        var items = new List<StructuredItemProjection>(elements.Count);
        for (int index = 0; index < elements.Count; index++)
        {
            JsonElement element = elements[index];
            TypedRef? positionalRef = index < state.SourceRefs.Count ? state.SourceRefs[index] : null;
            IReadOnlyList<TypedRef> embeddedRefs = ParseEmbeddedRefs(element);
            TypedRef? primaryRef = embeddedRefs.FirstOrDefault(item => item.RefType == "object") ?? positionalRef;
            string identity = FirstString(element, IdentityFields)
                ?? primaryRef?.ObjectId
                ?? $"{invocation.OperationId}:{index + 1}";
            string? revision = FirstString(element, RevisionFields) ?? primaryRef?.RevisionId;
            string? sha256 = FirstString(element, HashFields) ?? primaryRef?.Sha256;
            string kind = FirstString(element, ["kind", "object_kind", "entity_type", "type"])
                ?? KindFrom(invocation);
            string status = FirstString(element, StatusFields) ?? state.RawStatus;
            IReadOnlyList<PresentationField> fields = Flatten(element);
            string summary = FirstString(element, SummaryFields)
                ?? fields.FirstOrDefault(field => field.Path is not ("object_id" or "revision_id" or "sha256"))?.Value
                ?? identity;
            IReadOnlyList<TypedRef> refs = embeddedRefs
                .Concat(positionalRef is null ? [] : [positionalRef])
                .Distinct()
                .ToArray();
            string? deepLink = BuildDeepLink(invocation, identity, revision, sha256);
            items.Add(new(
                kind,
                identity,
                revision,
                sha256,
                status,
                summary,
                fields,
                refs,
                deepLink,
                invocation.ServiceId,
                invocation.OperationId,
                element.GetRawText()));
        }

        return new(
            state,
            new QueryBindingProjection(
                invocation.ServiceId,
                invocation.OperationId,
                state.SnapshotId,
                invocation.Selection,
                invocation.SelectorKey),
            items);
    }

    private static IReadOnlyList<PresentationField> Flatten(JsonElement element)
    {
        var fields = new List<PresentationField>();
        FlattenInto(element, string.Empty, fields, 0);
        return fields.Count == 0
            ? [new PresentationField("value", "Value", DisplayValue(element), element.ValueKind.ToString(), false, false)]
            : fields;
    }

    private static void FlattenInto(JsonElement value, string prefix, ICollection<PresentationField> output, int depth)
    {
        if (output.Count >= 96) return;
        if (value.ValueKind == JsonValueKind.Object && depth < 3)
        {
            foreach (JsonProperty property in value.EnumerateObject().OrderBy(item => item.Name, StringComparer.Ordinal))
            {
                string path = string.IsNullOrEmpty(prefix) ? property.Name : $"{prefix}.{property.Name}";
                if (property.Value.ValueKind == JsonValueKind.Object && depth < 2)
                {
                    FlattenInto(property.Value, path, output, depth + 1);
                    continue;
                }
                output.Add(Field(path, property.Value));
            }
            return;
        }
        output.Add(Field(string.IsNullOrEmpty(prefix) ? "value" : prefix, value));
    }

    private static PresentationField Field(string path, JsonElement value)
    {
        string label = string.Join(' ', path.Split(['_', '.'], StringSplitOptions.RemoveEmptyEntries)
            .Select(part => char.ToUpperInvariant(part[0]) + part[1..]));
        bool reference = path.EndsWith("_ref", StringComparison.Ordinal)
            || path.EndsWith("_refs", StringComparison.Ordinal)
            || path.Contains("sha256", StringComparison.OrdinalIgnoreCase);
        bool restricted = path.Contains("restricted", StringComparison.OrdinalIgnoreCase)
            && value.ValueKind == JsonValueKind.True;
        return new(path, label, DisplayValue(value), value.ValueKind.ToString().ToUpperInvariant(), reference, restricted);
    }

    private static string DisplayValue(JsonElement value) => value.ValueKind switch
    {
        JsonValueKind.String => value.GetString() ?? string.Empty,
        JsonValueKind.Null or JsonValueKind.Undefined => "NULL",
        JsonValueKind.True => "TRUE",
        JsonValueKind.False => "FALSE",
        JsonValueKind.Array => $"[{value.GetArrayLength()} items] " + string.Join(", ", value.EnumerateArray().Take(4).Select(Scalar)),
        JsonValueKind.Object => $"{{{value.EnumerateObject().Count()} fields}}",
        _ => value.GetRawText(),
    };

    private static string Scalar(JsonElement value) => value.ValueKind == JsonValueKind.String
        ? value.GetString() ?? string.Empty
        : value.ValueKind is JsonValueKind.Object or JsonValueKind.Array
            ? value.ValueKind.ToString().ToUpperInvariant()
            : value.GetRawText();

    private static string? FirstString(JsonElement element, IReadOnlyList<string> fields)
    {
        if (element.ValueKind != JsonValueKind.Object) return null;
        foreach (string field in fields)
        {
            if (!element.TryGetProperty(field, out JsonElement value)) continue;
            if (value.ValueKind == JsonValueKind.String && !string.IsNullOrWhiteSpace(value.GetString())) return value.GetString();
            if (value.ValueKind == JsonValueKind.Number) return value.GetRawText();
        }
        return null;
    }

    private static IReadOnlyList<TypedRef> ParseEmbeddedRefs(JsonElement element)
    {
        var refs = new List<TypedRef>();
        Walk(element, refs, 0);
        return refs.Distinct().ToArray();
    }

    private static void Walk(JsonElement element, ICollection<TypedRef> refs, int depth)
    {
        if (depth > 5) return;
        if (element.ValueKind == JsonValueKind.Object)
        {
            if (element.TryGetProperty("ref_type", out _) && element.TryGetProperty("sha256", out _))
            {
                try
                {
                    TypedRef? parsed = element.Deserialize<TypedRef>(ProtocolJson.Options);
                    if (parsed is not null) refs.Add(parsed);
                }
                catch (JsonException) { }
            }
            foreach (JsonProperty property in element.EnumerateObject()) Walk(property.Value, refs, depth + 1);
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (JsonElement item in element.EnumerateArray()) Walk(item, refs, depth + 1);
        }
    }

    private static string KindFrom(QueryInvocation invocation)
    {
        string operation = invocation.OperationId;
        string stem = operation.StartsWith("Query", StringComparison.Ordinal) ? operation[5..]
            : operation.StartsWith("List", StringComparison.Ordinal) ? operation[4..]
            : operation.StartsWith("Get", StringComparison.Ordinal) ? operation[3..]
            : operation;
        if (stem.EndsWith('s')) stem = stem[..^1];
        return string.Concat(stem.Select((character, index) =>
            index > 0 && char.IsUpper(character) ? $"-{char.ToLowerInvariant(character)}" : char.ToLowerInvariant(character).ToString()));
    }

    private static string? BuildDeepLink(QueryInvocation invocation, string identity, string? revision, string? sha256)
    {
        if (string.IsNullOrWhiteSpace(invocation.DeepLinkRoute) || string.IsNullOrWhiteSpace(identity)) return null;
        var query = new SortedDictionary<string, string>(StringComparer.Ordinal)
        {
            ["snapshot"] = invocation.SnapshotToken,
        };
        if (!string.IsNullOrWhiteSpace(revision)) query["revision"] = revision;
        if (!string.IsNullOrWhiteSpace(sha256)) query["sha256"] = sha256;
        if (!string.IsNullOrWhiteSpace(invocation.Selection.Selector)) query["selector"] = invocation.Selection.Selector;
        if (!string.IsNullOrWhiteSpace(invocation.Selection.Filter)) query["filter"] = invocation.Selection.Filter;
        foreach ((string key, string value) in invocation.Selection.Parameters) query[key] = value;
        string encoded = string.Join('&', query.Select(pair => $"{Uri.EscapeDataString(pair.Key)}={Uri.EscapeDataString(pair.Value)}"));
        return $"elba://{invocation.DeepLinkRoute}/{Uri.EscapeDataString(identity)}?{encoded}";
    }
}
