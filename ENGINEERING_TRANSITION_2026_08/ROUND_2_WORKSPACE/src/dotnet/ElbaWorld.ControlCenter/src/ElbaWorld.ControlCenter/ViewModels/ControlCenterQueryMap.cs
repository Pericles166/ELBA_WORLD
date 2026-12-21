using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Models.Presentation;

namespace ElbaWorld.ControlCenter.ViewModels;

public sealed record PageQueryDefinition(string ServiceId, string OperationId)
{
    public string Display => $"{ServiceId} / {OperationId}";
    public string FunctionalGroup => ControlCenterQueryMap.FunctionalGroup(ServiceId, OperationId);
    public string SelectorKey => ControlCenterQueryMap.SelectorKey(ServiceId, OperationId);
    public bool RequiresObjectId => ControlCenterQueryMap.RequiresObjectId(OperationId);
    public bool IsCollection => OperationId.StartsWith("List", StringComparison.Ordinal)
        || OperationId.StartsWith("Query", StringComparison.Ordinal);
    public string? DeepLinkRoute => ControlCenterQueryMap.DeepLinkRoute(ServiceId, OperationId);
    public string RequirementSummary => RequiresObjectId
        ? $"Exact {SelectorKey}, optional revision/hash/selector, and snapshot are required."
        : "Snapshot-bound query; filter, cursor, sort, and selector remain explicit.";
}

public sealed record QuerySectionProjection(
    string FunctionalGroup,
    string ServiceId,
    string OperationId,
    string SnapshotId,
    string LoadState,
    string IntegritySummary,
    QueryBindingProjection Binding,
    IReadOnlyList<StructuredItemProjection> Items,
    IReadOnlyList<TypedRef> SourceRefs,
    IReadOnlyList<IssueProjection> Issues,
    bool IsStale,
    bool IsPartial,
    bool IsRestricted)
{
    public string AccessibleSummary =>
        $"{FunctionalGroup}; {ServiceId} {OperationId}; {LoadState}; snapshot {SnapshotId}; " +
        $"{Items.Count} structured items; stale {IsStale}; partial {IsPartial}; restricted {IsRestricted}";
}

public sealed record QueryGroupProjection(string Name, IReadOnlyList<QuerySectionProjection> Sections)
{
    public string AccessibleSummary => $"{Name}; {Sections.Count} query sections; " +
        $"{Sections.Sum(section => section.Items.Count)} structured items";
}

public static class ControlCenterQueryMap
{
    private static PageQueryDefinition Q(string service, string operation) => new(service, operation);
    private static readonly IReadOnlyDictionary<string, IReadOnlyList<PageQueryDefinition>> Map =
        new Dictionary<string, IReadOnlyList<PageQueryDefinition>>(StringComparer.Ordinal)
        {
            ["System Overview"] =
            [
                Q("project-status-aggregator", "GetSnapshot"), Q("project-status-aggregator", "RefreshSnapshot"), Q("project-status-aggregator", "GetLaneEvidence"),
                Q("governance-read-service", "QueryAuthorities"), Q("qualification-read-service", "QueryQualifications"),
                Q("component-identity-service", "ListComponents"), Q("component-identity-service", "GetProtocolCompatibility"),
            ],
            ["Operations"] =
            [
                Q("hws-read-service", "GetExecutionAdmission"), Q("hws-read-service", "ListRunPackages"), Q("hws-read-service", "ListRuns"),
                Q("hws-read-service", "GetRun"), Q("hws-read-service", "GetTranche"), Q("hws-read-service", "GetCheckpointLineage"),
                Q("project-status-aggregator", "GetSnapshot"), Q("governance-read-service", "GetCapabilityDecision"),
            ],
            ["World Explorer"] =
            [
                Q("world-read-service", "GetWorld"), Q("world-read-service", "QueryRegions"), Q("world-read-service", "QueryCoverage"),
                Q("world-read-service", "GetResolutionHistory"), Q("world-read-service", "GetResidualBoundary"),
                Q("provenance-graph-service", "ResolveRef"), Q("proposal-query-service", "QueryProposals"),
                Q("proposal-query-service", "GetProposal"), Q("proposal-query-service", "GetProposalHistory"),
            ],
            ["Entities & Actors"] =
            [
                Q("entity-read-service", "QueryEntities"), Q("entity-read-service", "GetEntity"), Q("entity-read-service", "GetLifecycle"),
                Q("entity-read-service", "GetLineage"), Q("entity-read-service", "GetAgencyEpisodes"), Q("entity-read-service", "GetPoliticalFacets"),
                Q("entity-read-service", "GetRelationships"), Q("timeline-causal-read-service", "QueryCausalEdges"),
                Q("proposal-query-service", "QueryProposals"), Q("proposal-query-service", "GetProposal"), Q("proposal-query-service", "GetProposalHistory"),
            ],
            ["Timeline & Causality"] =
            [
                Q("timeline-causal-read-service", "QueryTimeline"), Q("timeline-causal-read-service", "GetEvent"),
                Q("timeline-causal-read-service", "GetProcess"), Q("timeline-causal-read-service", "QueryCausalEdges"),
                Q("timeline-causal-read-service", "TraceCause"), Q("timeline-causal-read-service", "TraceEffect"),
                Q("timeline-causal-read-service", "GetExecutionOrder"), Q("provenance-graph-service", "GetForwardGraph"),
            ],
            ["Branches & Uncertainty"] =
            [
                Q("branch-read-service", "ListBranches"), Q("branch-read-service", "GetBranch"), Q("branch-read-service", "CompareBranches"),
                Q("branch-read-service", "GetUncertainty"), Q("qualification-read-service", "GetQualification"),
                Q("proposal-query-service", "QueryProposals"), Q("proposal-query-service", "GetProposal"), Q("proposal-query-service", "GetProposalHistory"),
            ],
            ["Sources & Observations"] =
            [
                Q("ehs-query-service", "QuerySources"), Q("ehs-query-service", "QueryAccessEvents"), Q("ehs-query-service", "QueryObservations"),
                Q("ehs-query-service", "QueryEvidenceItems"), Q("governance-read-service", "GetCapabilityDecision"),
            ],
            ["Research & Claims"] =
            [
                Q("ehs-query-service", "QueryCharters"), Q("ehs-query-service", "QueryQuestions"), Q("ehs-query-service", "QueryActivityPlans"),
                Q("ehs-query-service", "QueryAgentRuns"), Q("ehs-query-service", "QueryEvidenceItems"), Q("ehs-query-service", "QueryCitations"),
                Q("ehs-query-service", "QueryHypotheses"), Q("ehs-query-service", "QueryClaims"), Q("ehs-query-service", "QueryClaimEvidenceLinks"),
                Q("ehs-query-service", "QueryExplanations"), Q("ehs-query-service", "QueryCounterfactualComparisons"),
                Q("ehs-query-service", "QueryIndependenceAssessments"), Q("ehs-query-service", "QueryRevisionImpacts"),
                Q("ehs-query-service", "QueryHarmRepresentations"),
            ],
            ["Review, Synthesis & Products"] =
            [
                Q("ehs-query-service", "QueryReviewSubmissions"), Q("ehs-query-service", "QueryReviewAssignments"),
                Q("ehs-query-service", "QueryReviewReports"), Q("ehs-query-service", "QueryAdjudications"),
                Q("ehs-query-service", "QuerySyntheses"), Q("ehs-query-service", "QueryRevisions"), Q("ehs-query-service", "QueryProducts"),
                Q("ehs-query-service", "QueryIndependenceAssessments"), Q("ehs-query-service", "QueryRevisionImpacts"),
            ],
            ["Governance & Qualification"] =
            [
                Q("governance-read-service", "QueryAuthorities"), Q("governance-read-service", "GetCapabilityDecision"),
                Q("governance-read-service", "QueryAssignments"), Q("governance-read-service", "QueryDecisionLineage"), Q("governance-read-service", "GetUnassignedDocket"),
                Q("qualification-read-service", "QueryQualifications"), Q("qualification-read-service", "GetQualification"),
                Q("qualification-read-service", "GetProfile"), Q("qualification-read-service", "GetSubjectDrift"),
            ],
            ["Provenance & Integrity"] =
            [
                Q("provenance-graph-service", "GetArtifact"), Q("provenance-graph-service", "ResolveRef"), Q("provenance-graph-service", "GetForwardGraph"),
                Q("provenance-graph-service", "GetReverseGraph"), Q("provenance-graph-service", "TraceSourceToProduct"),
                Q("provenance-graph-service", "GetGraphExportPayload"), Q("provenance-graph-service", "VerifyArtifact"),
                Q("provenance-graph-service", "VerifyDependencyClosure"), Q("provenance-graph-service", "VerifyCanonBinding"),
            ],
            ["Diagnostics & Settings"] =
            [
                Q("component-identity-service", "ListComponents"), Q("component-identity-service", "GetComponent"),
                Q("component-identity-service", "VerifyRuntimeIdentity"), Q("component-identity-service", "GetProtocolCompatibility"),
            ],
        };

    public static IReadOnlyList<PageQueryDefinition> ForPage(string title) =>
        Map.TryGetValue(title, out IReadOnlyList<PageQueryDefinition>? value) ? value : throw new InvalidOperationException("PAGE_QUERY_MAP_MISSING");

    public static IReadOnlyList<PageQueryDefinition> Union => Map.Values.SelectMany(value => value)
        .DistinctBy(value => (value.ServiceId, value.OperationId)).OrderBy(value => value.ServiceId).ThenBy(value => value.OperationId).ToArray();

    public static PageQueryDefinition? ForDeepLinkRoute(string route) => route switch
    {
        "overview" => Q("project-status-aggregator", "GetSnapshot"),
        "operations" => Q("hws-read-service", "GetExecutionAdmission"),
        "world" => Q("world-read-service", "GetWorld"),
        "entity" => Q("entity-read-service", "GetEntity"),
        "event" => Q("timeline-causal-read-service", "GetEvent"),
        "branch" => Q("branch-read-service", "GetBranch"),
        "proposal" => Q("proposal-query-service", "GetProposal"),
        "source" => Q("ehs-query-service", "QuerySources"),
        "access-event" => Q("ehs-query-service", "QueryAccessEvents"),
        "observation" => Q("ehs-query-service", "QueryObservations"),
        "question" => Q("ehs-query-service", "QueryQuestions"),
        "activity-plan" => Q("ehs-query-service", "QueryActivityPlans"),
        "agent-run" => Q("ehs-query-service", "QueryAgentRuns"),
        "evidence-item" => Q("ehs-query-service", "QueryEvidenceItems"),
        "citation" => Q("ehs-query-service", "QueryCitations"),
        "claim" => Q("ehs-query-service", "QueryClaims"),
        "claim-evidence-link" => Q("ehs-query-service", "QueryClaimEvidenceLinks"),
        "explanation" => Q("ehs-query-service", "QueryExplanations"),
        "comparison" => Q("ehs-query-service", "QueryCounterfactualComparisons"),
        "submission" => Q("ehs-query-service", "QueryReviewSubmissions"),
        "independence" => Q("ehs-query-service", "QueryIndependenceAssessments"),
        "synthesis" => Q("ehs-query-service", "QuerySyntheses"),
        "revision" => Q("ehs-query-service", "QueryRevisions"),
        "product" => Q("ehs-query-service", "QueryProducts"),
        "qualification" => Q("qualification-read-service", "GetQualification"),
        "artifact" or "provenance" => Q("provenance-graph-service", "GetArtifact"),
        "diagnostics" => Q("component-identity-service", "ListComponents"),
        _ => null,
    };

    public static bool RequiresObjectId(string operationId) =>
        !operationId.StartsWith("List", StringComparison.Ordinal)
        && !operationId.StartsWith("Query", StringComparison.Ordinal)
        && operationId is not (
            "GetSnapshot" or "RefreshSnapshot" or "GetExecutionAdmission" or
            "GetWorld" or "GetResidualBoundary" or "GetUnassignedDocket" or
            "GetProtocolCompatibility");

    public static string SelectorKey(string serviceId, string operationId)
    {
        if (!RequiresObjectId(operationId)) return "object_id";
        if (operationId == "GetLaneEvidence") return "lane_kind";
        if (operationId == "GetCapabilityDecision") return "capability_id";
        if (operationId is "GetRun" or "GetCheckpointLineage") return "run_id";
        if (operationId == "GetTranche") return "tranche_id";
        if (operationId == "GetProfile") return "profile_id";
        if (operationId == "GetSubjectDrift") return "subject_id";
        if (operationId.StartsWith("GetComponent", StringComparison.Ordinal) || operationId == "VerifyRuntimeIdentity") return "component_id";
        return serviceId switch
        {
            "entity-read-service" => "entity_id",
            "timeline-causal-read-service" => operationId == "GetProcess" ? "process_id" : "event_id",
            "branch-read-service" => "branch_id",
            "proposal-query-service" => "proposal_id",
            "qualification-read-service" => "qualification_id",
            "provenance-graph-service" => "object_id",
            "world-read-service" => "world_id",
            _ => "object_id",
        };
    }

    public static string? DeepLinkRoute(string serviceId, string operationId) => serviceId switch
    {
        "world-read-service" => "world",
        "entity-read-service" => "entity",
        "timeline-causal-read-service" => operationId == "GetEvent" ? "event" : null,
        "branch-read-service" => "branch",
        "proposal-query-service" => "proposal",
        "qualification-read-service" => "qualification",
        "provenance-graph-service" => "artifact",
        "ehs-query-service" => operationId switch
        {
            "QueryQuestions" => "question",
            "QueryActivityPlans" => "activity-plan",
            "QueryAgentRuns" => "agent-run",
            "QuerySources" => "source",
            "QueryAccessEvents" => "access-event",
            "QueryObservations" => "observation",
            "QueryEvidenceItems" => "evidence-item",
            "QueryCitations" => "citation",
            "QueryClaims" => "claim",
            "QueryClaimEvidenceLinks" => "claim-evidence-link",
            "QueryExplanations" => "explanation",
            "QueryCounterfactualComparisons" => "comparison",
            "QueryReviewSubmissions" => "submission",
            "QueryIndependenceAssessments" => "independence",
            "QuerySyntheses" => "synthesis",
            "QueryRevisions" => "revision",
            "QueryProducts" => "product",
            _ => null,
        },
        _ => null,
    };

    public static string FunctionalGroup(string serviceId, string operationId)
    {
        if (serviceId == "project-status-aggregator") return "Persistent lanes, frontiers, and clocks";
        if (serviceId == "component-identity-service") return operationId.Contains("Protocol", StringComparison.Ordinal) ? "Protocol compatibility" : "Component identity and drift";
        if (serviceId == "hws-read-service") return operationId switch
        {
            "GetExecutionAdmission" => "Execution admission",
            "ListRunPackages" => "Run package intake",
            "ListRuns" or "GetRun" => "Run registry and detail",
            "GetTranche" => "Tranche state",
            _ => "Checkpoint lineage",
        };
        if (serviceId == "world-read-service") return operationId switch
        {
            "GetWorld" or "QueryRegions" => "World and region registry",
            "QueryCoverage" => "Causal coverage",
            "GetResolutionHistory" => "Dynamic resolution",
            _ => "Residual causal boundary",
        };
        if (serviceId == "entity-read-service") return operationId switch
        {
            "QueryEntities" or "GetEntity" => "Entity registry and identity",
            "GetLifecycle" => "Lifecycle",
            "GetLineage" => "Lineage",
            "GetAgencyEpisodes" => "Historical agency",
            "GetPoliticalFacets" => "Political facets",
            _ => "Relationships and networks",
        };
        if (serviceId == "timeline-causal-read-service") return operationId switch
        {
            "QueryTimeline" or "GetEvent" => "Timeline and events",
            "GetProcess" => "Causal processes",
            "GetExecutionOrder" => "Deterministic execution order",
            _ => "Causal graph, feedback, and effects",
        };
        if (serviceId == "branch-read-service") return operationId switch
        {
            "ListBranches" or "GetBranch" => "Branch registry and identity",
            "CompareBranches" => "Branch comparison",
            _ => "Uncertainty",
        };
        if (serviceId == "proposal-query-service") return operationId == "GetProposalHistory" ? "Proposal history" : "Non-executable proposals";
        if (serviceId == "governance-read-service") return operationId switch
        {
            "QueryAuthorities" => "Authority and supersession",
            "QueryAssignments" => "Assignments",
            "QueryDecisionLineage" => "Decision lineage",
            "GetUnassignedDocket" => "Unassigned and external reconciliation docket",
            _ => "Capability decisions",
        };
        if (serviceId == "qualification-read-service") return operationId switch
        {
            "GetSubjectDrift" => "Qualification drift",
            "GetProfile" => "Qualification profiles",
            _ => "Qualification by exact subject and profile",
        };
        if (serviceId == "provenance-graph-service") return operationId switch
        {
            "GetForwardGraph" or "GetReverseGraph" or "TraceSourceToProduct" => "Provenance graph",
            "VerifyArtifact" or "VerifyDependencyClosure" or "VerifyCanonBinding" => "Integrity verification",
            _ => "Artifact identity and resolution",
        };
        if (serviceId == "ehs-query-service") return operationId switch
        {
            "QuerySources" or "QueryAccessEvents" => "Sources, access, and custody",
            "QueryObservations" or "QueryEvidenceItems" or "QueryCitations" => "Observation, evidence, and citation chain",
            "QueryCharters" or "QueryQuestions" or "QueryActivityPlans" or "QueryAgentRuns" => "Research and agent activity",
            "QueryHypotheses" or "QueryClaims" or "QueryClaimEvidenceLinks" or "QueryExplanations" or "QueryCounterfactualComparisons" => "Claims, causal explanation, and comparison",
            "QueryReviewSubmissions" or "QueryReviewAssignments" or "QueryReviewReports" or "QueryAdjudications" or "QueryIndependenceAssessments" => "Review and independence",
            "QuerySyntheses" or "QueryRevisions" or "QueryProducts" or "QueryRevisionImpacts" => "Synthesis, revision, and products",
            _ => "Harm representation",
        };
        return serviceId;
    }
}
