// Contract-bound wire models for contracts/v3 protocol objects. Do not add domain inference here.
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ElbaWorld.ControlCenter.Models.Protocol;

public sealed record ProtocolIdentity(
    string ProtocolVersion,
    string ContractVersion,
    string SchemaCatalogSha256,
    string RouteCatalogSha256);

public sealed record TypedRef(
    [property: JsonPropertyName("ref_type")] string RefType,
    [property: JsonPropertyName("object_id")] string? ObjectId,
    [property: JsonPropertyName("revision_id")] string? RevisionId,
    [property: JsonPropertyName("sha256")] string Sha256,
    [property: JsonPropertyName("schema_sha256")] string? SchemaSha256 = null,
    [property: JsonPropertyName("artifact_path_hint")] string? ArtifactPathHint = null,
    [property: JsonPropertyName("valid_time")] JsonElement? ValidTime = null,
    [property: JsonPropertyName("selector")] string? Selector = null)
{
    public static TypedRef Object(string objectId, string revisionId, string sha256) =>
        new("object", objectId, revisionId, sha256);
}

public sealed record ClientComponentIdentity(
    TypedRef ComponentIdentityRef,
    string ExecutableSha256);

public sealed record ClientHello(
    [property: JsonPropertyName("protocol_version")] string ProtocolVersion,
    [property: JsonPropertyName("component_identity_ref")] TypedRef ComponentIdentityRef,
    [property: JsonPropertyName("executable_sha256")] string ExecutableSha256,
    [property: JsonPropertyName("schema_catalog_sha256")] string SchemaCatalogSha256,
    [property: JsonPropertyName("supported_capabilities")] IReadOnlyList<string> SupportedCapabilities,
    [property: JsonPropertyName("nonce")] string Nonce);

public sealed record ServerHello(
    [property: JsonPropertyName("protocol_version")] string ProtocolVersion,
    [property: JsonPropertyName("component_identity_ref")] TypedRef ComponentIdentityRef,
    [property: JsonPropertyName("executable_sha256")] string ExecutableSha256,
    [property: JsonPropertyName("schema_catalog_sha256")] string SchemaCatalogSha256,
    [property: JsonPropertyName("accepted_capabilities")] IReadOnlyList<string> AcceptedCapabilities,
    [property: JsonPropertyName("session_id")] string SessionId,
    [property: JsonPropertyName("nonce")] string Nonce,
    [property: JsonPropertyName("status")] string Status);

public sealed record PageRequest(
    [property: JsonPropertyName("cursor")] string? Cursor,
    [property: JsonPropertyName("limit")] int Limit,
    [property: JsonPropertyName("sort")] string? Sort,
    [property: JsonPropertyName("filter")] string? Filter);

public sealed record QueryRequest(
    [property: JsonPropertyName("snapshot_token")] string SnapshotToken,
    [property: JsonPropertyName("page")] PageRequest Page)
{
    /// <summary>
    /// Route-specific read selectors are payload members rather than protocol
    /// envelope members.  Extension data preserves their exact governed names
    /// (for example entity_id or proposal_id) without inventing domain fields
    /// in this generated protocol boundary.
    /// </summary>
    [JsonExtensionData]
    public Dictionary<string, JsonElement>? Selectors { get; init; }
}

public sealed record SignatureEnvelope(
    [property: JsonPropertyName("profile")] string Profile,
    [property: JsonPropertyName("key_id")] string KeyId,
    [property: JsonPropertyName("signer_subject")] string SignerSubject,
    [property: JsonPropertyName("signature_base64url")] string SignatureBase64Url,
    [property: JsonPropertyName("signed_at")] string SignedAt,
    [property: JsonPropertyName("trust_policy_ref")] TypedRef TrustPolicyRef);

public sealed record CommandEnvelope(
    [property: JsonPropertyName("command_id")] string CommandId,
    [property: JsonPropertyName("command_type")] string CommandType,
    [property: JsonPropertyName("idempotency_key")] string IdempotencyKey,
    [property: JsonPropertyName("requested_action")] string RequestedAction,
    [property: JsonPropertyName("target_subject_ref")] TypedRef TargetSubjectRef,
    [property: JsonPropertyName("target_lane")] string TargetLane,
    [property: JsonPropertyName("branch_ref")] TypedRef BranchRef,
    [property: JsonPropertyName("realization_ref")] TypedRef RealizationRef,
    [property: JsonPropertyName("expected_snapshot_id")] string ExpectedSnapshotId,
    [property: JsonPropertyName("expected_revision")] int ExpectedRevision,
    [property: JsonPropertyName("principal_ref")] TypedRef PrincipalRef,
    [property: JsonPropertyName("session_ref")] TypedRef SessionRef,
    [property: JsonPropertyName("permission_context_ref")] TypedRef PermissionContextRef,
    [property: JsonPropertyName("authority_refs")] IReadOnlyList<TypedRef> AuthorityRefs,
    [property: JsonPropertyName("qualification_refs")] IReadOnlyList<TypedRef> QualificationRefs,
    [property: JsonPropertyName("input_refs")] IReadOnlyList<TypedRef> InputRefs,
    [property: JsonPropertyName("parameters")] JsonElement Parameters,
    [property: JsonPropertyName("parameters_sha256")] string ParametersSha256,
    [property: JsonPropertyName("requested_at")] string RequestedAt,
    [property: JsonPropertyName("not_after")] string NotAfter,
    [property: JsonPropertyName("nonce")] string Nonce,
    [property: JsonPropertyName("dry_run")] bool DryRun,
    [property: JsonPropertyName("write_plan_hash")] string? WritePlanHash,
    [property: JsonPropertyName("confirmation_token")] string? ConfirmationToken,
    [property: JsonPropertyName("correlation_id")] string CorrelationId,
    [property: JsonPropertyName("signature")] SignatureEnvelope Signature);

public sealed record ControlResponseEnvelope(
    [property: JsonPropertyName("request_id")] string RequestId,
    [property: JsonPropertyName("correlation_id")] string CorrelationId,
    [property: JsonPropertyName("status")] string Status,
    [property: JsonPropertyName("contract_version")] string ContractVersion,
    [property: JsonPropertyName("snapshot_id")] string SnapshotId,
    [property: JsonPropertyName("source_refs")] IReadOnlyList<TypedRef> SourceRefs,
    [property: JsonPropertyName("as_of_transaction_time")] JsonElement AsOfTransactionTime,
    [property: JsonPropertyName("staleness")] string Staleness,
    [property: JsonPropertyName("payload")] JsonElement Payload,
    [property: JsonPropertyName("error")] string? Error);

public sealed record LaneProjection(
    string Kind,
    string? Value,
    string Status,
    string Precision,
    TypedRef? SourceRef,
    TypedRef? AuthorityRef,
    string? ReasonKey,
    string? AsOf)
{
    public string Source => SourceRef is null ? "NO CONTENT-BOUND SOURCE" : $"{SourceRef.ObjectId ?? SourceRef.ArtifactPathHint}@{SourceRef.RevisionId}#{SourceRef.Sha256}";
    public string Authority => AuthorityRef is null ? "NO AUTHORITY INFERRED" : $"{AuthorityRef.ObjectId}@{AuthorityRef.RevisionId}#{AuthorityRef.Sha256}";
    public string AccessibleName => $"Lane {Kind}; value {Value ?? "unknown"}; status {Status}; source {Source}; authority {Authority}";
}

public sealed record HistoricalClockProjection(
    string Kind,
    string? Value,
    string Precision,
    string Status,
    TypedRef? SourceRef,
    TypedRef? AuthorityRef,
    string? UnknownReason);

public sealed record StatusFrontierProjection(
    string Kind,
    string? Value,
    string Status,
    TypedRef? SubjectRef,
    IReadOnlyList<TypedRef> EvidenceRefs,
    string? AsOf,
    string? ReasonKey);

public sealed record PermissionProjection(
    string CommandType,
    string Decision,
    string ReasonKey,
    TypedRef? PrincipalRef = null,
    TypedRef? SubjectRef = null,
    TypedRef? PermissionSnapshotRef = null,
    IReadOnlyList<TypedRef>? ProvenanceRefs = null)
{
    public bool IsContentBound =>
        Decision == "ALLOW" && PrincipalRef is not null && SubjectRef is not null &&
        PermissionSnapshotRef is not null && ProvenanceRefs is { Count: > 0 };
    public string AccessibleName => $"Command {CommandType}; permission {Decision}; reason {ReasonKey}; content bound {IsContentBound}";
}

public sealed record IssueProjection(
    string Code,
    string ReasonKey,
    string Summary,
    string Severity,
    string? DiagnosticReason = null,
    TypedRef? SourceRef = null,
    TypedRef? ReceiptRef = null,
    string? AllowedNextAction = null);

public sealed record PageProjection(
    string SnapshotId,
    DateTimeOffset SnapshotAsOf,
    string LoadState,
    bool IsStale,
    IReadOnlyList<string> StalenessReasons,
    IReadOnlyList<LaneProjection> Lanes,
    IReadOnlyList<HistoricalClockProjection> Clocks,
    IReadOnlyList<StatusFrontierProjection> Frontiers,
    IReadOnlyList<PermissionProjection> Permissions,
    IReadOnlyList<IssueProjection> Issues,
    IReadOnlyList<string> Items,
    IReadOnlyList<TypedRef> SourceRefs,
    IReadOnlyList<string> PartialSections,
    IReadOnlyList<string> RestrictedSections,
    string IntegritySummary,
    string RawStatus);

public sealed record CommandResultProjection(
    string CommandId,
    string CorrelationId,
    string Status,
    string? Outcome,
    string? ErrorCode,
    TypedRef? ValidationReceiptRef,
    TypedRef? AuthorizationDecisionRef,
    TypedRef? ExecutionRef,
    IReadOnlyList<TypedRef> CommittedRevisionRefs,
    TypedRef? AuditReceiptRef,
    IReadOnlyList<string> ChangedDestinations,
    JsonElement? WritePlan = null,
    string? WritePlanHash = null,
    TypedRef? PreStateRef = null,
    TypedRef? PostStateRef = null,
    string? StartedAt = null,
    string? CompletedAt = null,
    TypedRef? ExecutorRef = null)
{
    public bool HasAuthoritativeWritePlan => WritePlan is not null && WritePlanHash is { Length: 64 };
    public string DisplayText =>
        $"{Status}:{Outcome ?? ErrorCode ?? "NO_OUTCOME"}; correlation={CorrelationId}; " +
        $"write-plan={WritePlanHash ?? "NONE"}; validation={ValidationReceiptRef?.Sha256 ?? "UNAVAILABLE"}; " +
        $"audit={AuditReceiptRef?.Sha256 ?? "UNAVAILABLE"}";
}
