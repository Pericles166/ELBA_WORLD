namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;

using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Navigation;

/// <summary>Production composition for the approved accessible detail workbenches.</summary>
public static class DetailWorkbenchRegistry
{
    public static IReadOnlyList<DialogViewModelBase> ForPage(string title) => title switch
    {
        "System Overview" => [new PermissionDecisionViewModel(), new ErrorDetailViewModel()],
        "Operations" =>
        [
            new PackageValidationViewModel(),
            new CommandConfirmationViewModel
            {
                Action = "NOT_BOUND", Target = "NOT_BOUND", Authority = "NOT_BOUND",
                WritePlanHash = "NOT_BOUND", RollbackSemantics = "NOT_BOUND", IsAuthorized = false,
            },
            new ArtifactVerificationViewModel(),
        ],
        "World Explorer" => [new ProposalDetailViewModel(), new ArtifactVerificationViewModel()],
        "Entities & Actors" => [new ProposalDetailViewModel(), new CausalExplanationViewModel()],
        "Timeline & Causality" => [new CausalExplanationViewModel(), new CounterfactualComparisonViewModel()],
        "Branches & Uncertainty" => [new ProposalDetailViewModel(), new CounterfactualComparisonViewModel()],
        "Sources & Observations" => [new EvidenceAdmissionViewModel(), new EvidenceItemViewModel(), new CitationBindingViewModel()],
        "Research & Claims" =>
        [
            new ResearchQuestionViewModel(), new ActivityPlanViewModel(), new AgentRunProvenanceViewModel(), new EvidenceItemViewModel(),
            new CitationBindingViewModel(), new CausalExplanationViewModel(), new CounterfactualComparisonViewModel(),
            new IndependenceAssessmentViewModel(), new SynthesisWorkbenchViewModel(), new RevisionWorkbenchViewModel(), new RevisionImpactViewModel(),
        ],
        "Review, Synthesis & Products" =>
        [
            new ReviewAssignmentViewModel(), new IndependenceAssessmentViewModel(), new ReviewReportViewModel(), new AdjudicationViewModel(),
            new SynthesisWorkbenchViewModel(), new RevisionWorkbenchViewModel(), new RevisionImpactViewModel(), new CitationBindingViewModel(),
        ],
        "Governance & Qualification" => [new PermissionDecisionViewModel(), new PackageValidationViewModel(), new ErrorDetailViewModel()],
        "Provenance & Integrity" => [new ArtifactVerificationViewModel(), new RevisionImpactViewModel(), new ErrorDetailViewModel()],
        "Diagnostics & Settings" => [new ArtifactVerificationViewModel(), new ErrorDetailViewModel()],
        _ => throw new InvalidOperationException("DETAIL_WORKBENCH_MAP_MISSING"),
    };

    public static void Bind(
        IReadOnlyList<DialogViewModelBase> workbenches,
        StructuredItemProjection item,
        QuerySectionProjection section)
    {
        string route = Route(item);
        string[] preferred = route switch
        {
            "proposal" => [nameof(ProposalDetailViewModel)],
            "question" => [nameof(ResearchQuestionViewModel)],
            "activity-plan" => [nameof(ActivityPlanViewModel)],
            "agent-run" => [nameof(AgentRunProvenanceViewModel)],
            "evidence-item" => [nameof(EvidenceItemViewModel), nameof(EvidenceAdmissionViewModel)],
            "citation" => [nameof(CitationBindingViewModel)],
            "explanation" => [nameof(CausalExplanationViewModel)],
            "comparison" => [nameof(CounterfactualComparisonViewModel)],
            "independence" => [nameof(IndependenceAssessmentViewModel)],
            "submission" => [nameof(ReviewAssignmentViewModel), nameof(ReviewReportViewModel)],
            "synthesis" => [nameof(SynthesisWorkbenchViewModel)],
            "revision" => [nameof(RevisionWorkbenchViewModel), nameof(RevisionImpactViewModel)],
            "artifact" => [nameof(ArtifactVerificationViewModel)],
            "qualification" => [nameof(PackageValidationViewModel), nameof(PermissionDecisionViewModel)],
            "entity" or "event" => [nameof(CausalExplanationViewModel)],
            _ => [],
        };
        DialogViewModelBase[] targets = workbenches
            .Where(workbench => preferred.Contains(workbench.GetType().Name, StringComparer.Ordinal))
            .ToArray();
        if (targets.Length == 0 && workbenches.Count > 0) targets = [workbenches[0]];
        foreach (DialogViewModelBase target in targets) target.Bind(item, section);
    }

    public static void MarkRevisionRequired(IReadOnlyList<DialogViewModelBase> workbenches, DeepLink link)
    {
        if (workbenches.Count > 0) workbenches[0].RequireRevision(link);
    }

    private static string Route(StructuredItemProjection item)
    {
        if (Uri.TryCreate(item.ImmutableDeepLink, UriKind.Absolute, out Uri? uri)) return uri.Host;
        return item.Kind;
    }
}
