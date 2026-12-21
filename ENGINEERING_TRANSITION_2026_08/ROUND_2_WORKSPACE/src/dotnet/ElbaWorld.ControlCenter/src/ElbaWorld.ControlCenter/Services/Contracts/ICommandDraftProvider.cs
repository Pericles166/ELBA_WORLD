using ElbaWorld.ControlCenter.Models.Generated;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services.Contracts;

/// <summary>
/// A request for a closed, externally authorized command draft. The GUI passes
/// only content-bound selections; it never constructs authority or signatures.
/// </summary>
public sealed record CommandPreparationRequest(
    string CommandType,
    string TargetLane,
    string ExpectedSnapshotId,
    int ExpectedRevision,
    TypedRef TargetSubjectRef,
    TypedRef PrincipalRef,
    TypedRef SessionRef,
    TypedRef PermissionSnapshotRef,
    IReadOnlyList<TypedRef> PermissionProvenanceRefs,
    TypedRef BranchRef,
    TypedRef RealizationRef,
    IReadOnlyList<TypedRef> QualificationRefs,
    IReadOnlyList<TypedRef> InputRefs,
    JsonElement Parameters,
    string ParametersSha256,
    string IntentSchemaId,
    bool DryRun,
    string? ConfirmedWritePlanHash);

public sealed record PreparedCommand(
    CommandEnvelope Envelope,
    string AuthoritySummary,
    string TargetSummary,
    string RollbackSemantics);

public interface ICommandDraftProvider
{
    bool IsAvailable { get; }
    Task<PreparedCommand> PrepareAsync(CommandPreparationRequest request, CancellationToken cancellationToken);
}
