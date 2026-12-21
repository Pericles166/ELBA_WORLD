using ElbaWorld.ControlCenter.Models.Generated;

namespace ElbaWorld.ControlCenter.Models.Presentation;

public sealed record ComponentDisplay(string ComponentId,string SourceHash,string RuntimeHash,string Status,string QualificationProfile);
public sealed record AuthorityDisplay(string Subject,string Scope,string Resolution,string EvidenceBoundary);
public sealed record ProvenanceEdgeDisplay(string FromRef,string ToRef,string Relation,string IntegrityStatus);
public sealed record DialogRequest(string DialogKind,string Title,string AccessibleSummary,bool IsDestructive,string? ConfirmationToken);

/// <summary>
/// Exact user-visible query binding.  It is deliberately independent from a
/// domain authority decision: selecting an object never grants a capability.
/// </summary>
public sealed record QuerySelection(
    string? ObjectId,
    string? RevisionId,
    string? Sha256,
    string? Selector,
    string? Cursor,
    int Limit,
    string? Sort,
    string? Filter,
    IReadOnlyDictionary<string, string> Parameters)
{
    public static QuerySelection Empty { get; } = new(null, null, null, null, null, 100, "identity", null,
        new Dictionary<string, string>(StringComparer.Ordinal));

    public string AccessibleSummary =>
        $"object {ObjectId ?? "ANY"}; revision {RevisionId ?? "UNRESOLVED"}; hash {Sha256 ?? "UNBOUND"}; " +
        $"selector {Selector ?? "NONE"}; filter {Filter ?? "NONE"}; cursor {Cursor ?? "FIRST"}; limit {Limit}";
}

public sealed record QueryInvocation(
    string ServiceId,
    string OperationId,
    string SnapshotToken,
    QuerySelection Selection,
    string SelectorKey = "object_id",
    string? DeepLinkRoute = null);

public sealed record QueryBindingProjection(
    string ServiceId,
    string OperationId,
    string SnapshotId,
    QuerySelection Selection,
    string SelectorKey)
{
    public string AccessibleSummary =>
        $"{ServiceId} {OperationId}; snapshot {SnapshotId}; selector key {SelectorKey}; {Selection.AccessibleSummary}";
}

public sealed record PresentationField(
    string Path,
    string Label,
    string Value,
    string ValueKind,
    bool IsReference,
    bool IsRestricted)
{
    public string AccessibleSummary => $"{Label}: {Value}";
}

/// <summary>
/// A schema-neutral but typed presentation object.  Canonical JSON is retained
/// only as an expandable diagnostic value; screens render Fields and identity.
/// </summary>
public sealed record StructuredItemProjection(
    string Kind,
    string Identity,
    string? RevisionId,
    string? Sha256,
    string Status,
    string Summary,
    IReadOnlyList<PresentationField> Fields,
    IReadOnlyList<TypedRef> SourceRefs,
    string? ImmutableDeepLink,
    string ServiceId,
    string OperationId,
    string CanonicalJson)
{
    public bool IsContentBound => !string.IsNullOrWhiteSpace(Identity)
        && !string.IsNullOrWhiteSpace(RevisionId)
        && Sha256 is { Length: 64 };
    public string AccessibleSummary =>
        $"{Kind} {Identity}; revision {RevisionId ?? "UNRESOLVED"}; status {Status}; {Summary}";
    public override string ToString() => AccessibleSummary;
}

public sealed record FunctionalPageProjection(
    PageProjection State,
    QueryBindingProjection Binding,
    IReadOnlyList<StructuredItemProjection> Items);
