# ELBA WORLD V3 Round-2 Complete Implementation Blueprint

**Document:** `ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md`  
**Prepared:** 2026-08-25, Asia/Shanghai  
**Round:** Codex Round 1 of 2  
**Execution status:** `READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION`  
**Implementation workspace:** `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`  
**Implementation branch:** `engineering/v3-complete-implementation`  
**Verified policy HEAD:** `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8`  
**Preimplementation rollback commit:** `5d7f214aa81713e034127ea7a1b3341b447ce4fe`  
**Round-1 action:** specification and isolated-workspace preparation only; no V3 remediation or substantive implementation  
**Remediation:** `NO REMEDIATION`

## 0. Purpose and execution rule

This is the direct execution plan for the second and final Codex round. Round 2 is an implementation, integration, verification, GUI-completion and operational-acceptance round. It is not another architecture review, discovery phase, prototype, MVP or specification round.

The approved architecture is fixed by:

- `D:\ELBA_WORLD\ARCH_REVIEW_2026_08\RESOLUTION\ELBA_WORLD_ARCHITECTURE_DECISION_RESOLUTION_v1.0.md`, SHA-256 `c5a312122e40cd3fbddd20dd39b77b810bb2df91aca5a6b9c08bd81df311e718`;
- `D:\ELBA_WORLD\ARCH_REVIEW_2026_08\RESOLUTION\ELBA_WORLD_ARCHITECTURE_BASELINE_STATUS_v1.0.md`, SHA-256 `75481038b272e7c8ecc5a432c68b70446770b85c095ba47f16e65b84059cac93`;
- `ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md` in this Round-1 directory;
- `ELBA_WORLD_V3_GUI_AND_CONTROL_CENTER_SPECIFICATION_v1.0.md` in this Round-1 directory;
- the reconciled component facts and gaps in `ELBA_WORLD_ENGINEERING_BASELINE_AND_ARCHITECTURE_GAP_MAP_v1.0.md`.

If an implementation detail is not repeated here, implement the requirement in those controlling specifications. Do not reinterpret an omission in this blueprint as permission to omit an approved capability.

Round 2 must finish with a complete, integrated V3 implementation baseline covering META-ARCH-001 and DEC-ARCH-001 through DEC-ARCH-017. A working GUI, EHS Agent workflow, global causal-presence mechanism, dynamic entity ecology, causal scheduler, multi-resolution behavior, observation boundary, migration tooling and conformance evidence are all required.

## 1. Round-2 entry contract

### 1.1 Mandatory preflight

Round 2 begins by verifying, not recreating, the isolated repository:

```powershell
Set-Location -LiteralPath 'D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE'
git status --short --branch
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD
Get-FileHash -Algorithm SHA256 -LiteralPath '.\WORKSPACE_POLICY.md'
Get-FileHash -Algorithm SHA256 -LiteralPath '.\.gitignore'
```

Expected values:

```text
branch = engineering/v3-complete-implementation
HEAD   = 00db3ccf62fa5f2504d1c91cfb1d2621174aeee8
WORKSPACE_POLICY.md SHA-256 = 1dd8c20c11062ed98548eaad3137aefda09ec31fe9b061303380bc3a905dfc55
.gitignore SHA-256           = 2509c2faceae025805f7c440c2ab29140af330696b81452321573c7f2969cfa4
```

`5d7f214aa81713e034127ea7a1b3341b447ce4fe` remains the immutable preimplementation rollback point. `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8` is the second policy-only commit that hardens the HWS umbrella protection; neither commit contains V3 functionality. If the branch, current policy HEAD or `WORKSPACE_POLICY.md` differs, stop implementation until the difference is reconciled and recorded. Do not reset, clean, overwrite or recommit the production-root repository to make the check pass.

Before importing any legacy artifact, re-hash the two controlling Resolution files and compare them to the hashes above. A mismatch is a controlling-input failure, not an invitation to select a newer-looking document.

### 1.2 Sole writable implementation boundary

All Round-2 source, contracts, tests, migrations, generated nonofficial fixtures, build products and candidate evidence are written only beneath:

```text
D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE
```

The following are protected read-only inputs:

```text
D:\ELBA_WORLD\HWS
D:\ELBA_WORLD\HWS\authoritative
D:\ELBA_WORLD\HWS\sources
D:\ELBA_WORLD\HWS\envs
D:\ELBA_WORLD\HWS\official_runs
D:\ELBA_WORLD\HWS\official_tranches
D:\ELBA_WORLD\HWS\governance
D:\ELBA_WORLD\HWS\evidence
D:\ELBA_WORLD\EHS
D:\ELBA_WORLD\Governance
D:\ELBA_WORLD\History
D:\ELBA_WORLD\Archive
D:\ELBA_WORLD\Packages
D:\ELBA_WORLD\ARCH_REVIEW_2026_08
D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_1
```

`D:\ELBA_WORLD\HWS` is the controlling umbrella protection; the listed HWS descendants are explicit high-risk examples, not an exhaustive allow-list boundary. Tests and tools must reject a configured output path that resolves inside any protected root. Symlink, junction and relative-path traversal checks must use resolved absolute paths. No test may start the installed production controller, modify the production Python environment or append to an existing run/tranche directory.

### 1.3 Git and rollback discipline

- Preserve `5d7f214aa81713e034127ea7a1b3341b447ce4fe` as the immutable preimplementation rollback point.
- Work only on `engineering/v3-complete-implementation` unless a narrowly scoped repair branch is necessary.
- Make one acceptance-backed commit at the end of each work package described below.
- Create the named annotated checkpoint tag only after that package's tests and evidence pass.
- Do not squash migration, evidence or contract commits into implementation commits.
- Do not use destructive reset as rollback. Investigate from a new branch at the preceding tag; recover the main implementation line through explicit revert/fix commits.
- Generated raw logs and disposable runtime state remain ignored. Compact evidence summaries, manifests, schema catalogs, migration receipts and release indexes are tracked.

### 1.4 Implementation gates versus authority gates

The following gates must not be conflated:

| Gate | Meaning | Round-2 implementation action | Authority effect |
|---|---|---|---|
| `I0_INPUT_VERIFIED` | Exact controlling and legacy inputs match expected hashes | Import only through content-addressed tooling | None |
| `I1_CONTRACTS_COMPLETE` | V3 schemas, invariants and protocol are executable | Generate validators and contract fixtures | None |
| `I2_COMPONENTS_COMPLETE` | World, EHS, control plane and GUI are implemented | Run component tests | None |
| `I3_MIGRATION_REHEARSED` | Legacy state migrates in disposable space with a loss ledger | Produce derived nonofficial candidate state | Does not replace Actual or Canon |
| `I4_INTEGRATION_ACCEPTED` | Complete nonofficial end-to-end flow passes | Produce integration evidence | Does not authorize official execution |
| `Q0_QUALIFICATION_READY` | Qualification subjects and evidence envelopes are complete | Generate qualification-candidate packages | Does not self-grant qualification |
| `Q1_QUALIFICATION_GRANTED` | Named external authority has accepted exact subjects | Only perform if Round-2 authorization explicitly permits it | Narrow, profile-specific qualification only |
| `A0_ACTIVATION_AUTHORIZED` | Exact baseline/migration/runtime/UI activation is authorized | Production side-by-side installation, production pointer selection or controlled activation; isolated staging rehearsal occurs before this gate | No Canon or publication implication |
| `A1_OFFICIAL_EXECUTION_AUTHORIZED` | Exact execution subject has official-run authority | May execute only when explicitly authorized | Creates only the authorized execution lane |
| `C0_CANON_DECIDED` | Exact branch/run/checkpoint has a Canon decision | Display/import exact decision reference | Never inferred from date |
| `P0_PUBLICATION_AUTHORIZED` | Exact EHS product may be published | Export only the authorized product hash | Independent of qualification and Canon |

Round 2 must implement and test every gate. If official qualification, activation, official execution, Canon admission or publication is not explicitly authorized in the Round-2 instruction, stop at the preceding candidate gate and report `NOT_AUTHORIZED_IN_CURRENT_ROUND`. If the locally available evidence cannot reconcile a potentially external authority, report `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`; never infer that external authority is absent. These are not implementation blockers and must not reduce implementation scope.

## 2. Target component partition

| Component | Owns | Must not own |
|---|---|---|
| `contracts/v3` | Versioned JSON schemas, protocol, fixtures, invariant catalog | Runtime status or mutable state |
| `elba_world_runtime` | World state, entity ecology, agency, causal processes, scheduler, resolution, branches, sources/observations, HWS adapters | Canon, EHS claims, publication authority |
| HWS 3.5 legacy dependency | Validated legacy transition/event/RNG/checkpoint primitives and specialist federates | V3 top-level ontology, scheduler, global-coverage claim or V3 qualification |
| `elba_ehs` | Research questions, evidence admission, claims, hypotheses, review, synthesis, revision, products and Agent provenance | HWS progression veto, Actual mutation, Canon grant, official publication grant |
| `elba_control` | Present-state reduction, authority/permission evaluation, read projections, command mediation, audit receipts and GUI protocol | Domain truth invention or date-derived authority |
| `ElbaWorld.ControlCenter` | Operator presentation and commands through typed control-plane contracts | Direct filesystem mutation, direct hwsctl/tranchectl execution or authority inference |
| Governance artifacts | Approval, authority, permission, qualification and activation evidence | Simulation dynamics |

Required flow:

```text
Foundational Canon + exact frontier + capability/model baseline
  -> V3 World Runtime
  -> typed world events/processes and world-generated traces/sources
  -> observer access and observations
  -> EHS evidence admission
  -> claims/hypotheses/explanations/reviews/synthesis
  -> governed historiographical products

Authority artifacts + component identities + lane clocks
  -> elba_control present-state reducer and command gate
  -> Control Center read models and explicit operator actions
```

HWS progression is independent of EHS availability, research status, review status and Canon status. EHS receives only observation/evidence interfaces, never ordinary omniscient access to the world truth store.

## 3. Required repository layout

Round 2 must converge on the following tree. Additional generated files are allowed only where the tree identifies a generated/evidence directory; approved capabilities may not be hidden in unnamed experimental folders.

```text
ROUND_2_WORKSPACE/
  .editorconfig
  .gitignore
  Directory.Build.props
  Directory.Packages.props
  global.json
  README.md
  WORKSPACE_POLICY.md
  pyproject.toml
  uv.lock

  contracts/v3/
    README.md
    schema_catalog.json
    object-envelope.schema.json
    integrated_baseline_manifest.schema.json
    identity/
      typed-ref.schema.json
      component-identity.schema.json
      principal-identity.schema.json
      branch-identity.schema.json
    status/
      historical-instant.schema.json
      multi-clock-set.schema.json
      lane-frontier.schema.json
      project-status-snapshot.schema.json
      stale-declaration.schema.json
      staleness-assessment.schema.json
    authority/
      authority-envelope.schema.json
      permission-decision.schema.json
      signed-envelope.schema.json
      capability-grant.schema.json
      authorization-decision.schema.json
      authority-resolution-result.schema.json
      write-boundary.schema.json
      signature-envelope.schema.json
      trust-policy.schema.json
      trust-root-update-envelope.schema.json
      supersession-edge.schema.json
      trust-binding.schema.json
      signature-test-vectors.json
    qualification/
      qualification-envelope.schema.json
      qualification-profile.schema.json
      qualification-candidate.schema.json
    operation/
      command-envelope.schema.json
      command-result.schema.json
      audit-receipt.schema.json
      write-plan.schema.json
    proposal/
      proposal-envelope.schema.json
      resolution-change-proposal.schema.json
      entity-change-proposal.schema.json
      branch-intervention-proposal.schema.json
    canon/
      canon-decision.schema.json
      canon-admission-record.schema.json
    world/
      world-state.schema.json
      world-summary.schema.json
      frontier-contract.schema.json
      state-fact.schema.json
      entity.schema.json
      entity-summary.schema.json
      entity-detail.schema.json
      entity-assertion.schema.json
      relation.schema.json
      lifecycle-event.schema.json
      lifecycle-lineage.schema.json
      lineage-allocation.schema.json
      agency-episode.schema.json
      belief-state.schema.json
      memory-state.schema.json
      relationship-view.schema.json
      decision-policy.schema.json
      political-facets.schema.json
      decision-trace.schema.json
      causal-event.schema.json
      timeline-event.schema.json
      causal-edge.schema.json
      causal-process.schema.json
      causal-effect.schema.json
      federate-contract.schema.json
      scheduler-manifest.schema.json
      resolution-profile.schema.json
      resolution-transition.schema.json
      region-resolution.schema.json
      coverage-manifest.schema.json
      uncertainty.schema.json
      path-dependence-carrier.schema.json
      branch-manifest.schema.json
      branch-summary.schema.json
      world-trace.schema.json
      generated-source.schema.json
      access-event.schema.json
      observation.schema.json
      harm-process.schema.json
      semantic-vocabulary.schema.json
      semantic-assertion.schema.json
      semantic-mapping.schema.json
      checkpoint-manifest.schema.json
    ehs/
      research-charter.schema.json
      research-question.schema.json
      activity-plan.schema.json
      agent-identity.schema.json
      agent-run.schema.json
      source-family.schema.json
      source-instance.schema.json
      evidence-admission.schema.json
      evidence-item.schema.json
      citation.schema.json
      claim.schema.json
      claim-evidence-link.schema.json
      claim-dependency.schema.json
      hypothesis.schema.json
      causal-explanation.schema.json
      counterfactual-comparison.schema.json
      review-submission.schema.json
      review-assignment.schema.json
      review-report.schema.json
      adjudication.schema.json
      review-record.schema.json
      independence-assessment.schema.json
      synthesis.schema.json
      revision.schema.json
      revision-impact.schema.json
      product.schema.json
      ai-provider-identity.schema.json
      tool-invocation.schema.json
      claim-policy.schema.json
      harm-review.schema.json
      harm-representation.schema.json
    protocol/
      client-hello.schema.json
      server-hello.schema.json
      request.schema.json
      response.schema.json
      event-notification.schema.json
      error-descriptor.schema.json
      error-code-catalog.json
      route-catalog.json
    fixtures/
      valid/
      invalid/
      compatibility/

  src/python/elba_world_runtime/
    __init__.py
    canonical_json.py
    identity.py
    baseline.py
    authority.py
    contracts.py
    state.py
    transaction.py
    checkpoint.py
    provenance.py
    entity_store.py
    assertions.py
    lifecycle.py
    lineage.py
    agency.py
    memory.py
    semantics.py
    causality.py
    processes.py
    scheduler.py
    conservation.py
    resolution.py
    coverage.py
    uncertainty.py
    branches.py
    traces.py
    sources.py
    observation.py
    harm.py
    qualification.py
    storage/
      __init__.py
      object_store.py
      sqlite_projection.py
      append_log.py
    adapters/
      __init__.py
      europe1890.py
      hws35/
        __init__.py
        kernel.py
        state_projection.py
        actor_projection.py
        federate_adapter.py
        event_bridge.py
        rng_bridge.py
        checkpoint_bridge.py
        diagnostics.py
    federates/
      __init__.py
      entity_lifecycle.py
      political_order.py
      global_flows.py
      resolution_transition.py
      observation_generation.py
    resources/global_world_v1/
      capability_manifest.json
      entity_registry.json
      polity-state-government-registry.json
      territory-registry.json
      population-registry.json
      institution-registry.json
      network-registry.json
      semantic-vocabulary-registry.json
      default-resolution-profiles.json
      source-ecology.json
      baseline-uncertainty.json
      coverage/
        diplomacy.json
        security.json
        trade.json
        finance.json
        migration.json
        resources.json
        environment.json
        disease.json
        infrastructure-technology.json
        information-media.json
        transnational.json

  src/python/elba_ehs/
    __init__.py
    cli.py
    identity/
      __init__.py
      principals.py
      agents.py
      providers.py
      tools.py
    permissions/
      __init__.py
      capabilities.py
      policy.py
      authorization.py
    catalog/
      __init__.py
      sources.py
      observations.py
      evidence.py
      citations.py
      store.py
    research/
      __init__.py
      charters.py
      questions.py
      hypotheses.py
      graph.py
    claims/
      __init__.py
      claims.py
      links.py
      explanations.py
      counterfactuals.py
    orchestration/
      __init__.py
      activity_plan.py
      queue.py
      agent_executor.py
      provider_registry.py
      tool_policy.py
      roles.py
      providers/
        deterministic_test.py
        openai_responses.py
    review/
      __init__.py
      assignment.py
      independence.py
      red_team.py
      disposition.py
    synthesis/
      __init__.py
      synthesis.py
      revision.py
      dependency_invalidation.py
    products/
      __init__.py
      product.py
      rendering.py
      publication.py
    policy/
      __init__.py
      claim_policy.py
      harm.py
      retention.py
    api/
      __init__.py
      commands.py
      queries.py
      workflow.py
      observation_reader.py
    validation/
      schemas.py
      invariants.py

  src/python/elba_control/
    __init__.py
    server.py
    authority/
      __init__.py
      resolver.py
      models.py
    protocol/
      framing.py
      messages.py
      handshake.py
      routes.py
      errors.py
    queries/
      project_status.py
      component_identity.py
      hws.py
      world.py
      entity.py
      timeline.py
      branch.py
      proposal.py
      ehs.py
      governance.py
      qualification.py
      provenance.py
    commands/
      operations.py
      tranche_admission.py
      doctor.py
      canon_delivery.py
      ehs_gateway.py
      governance_package.py
      proposal_gateway.py
      export.py
    security/
      authorization.py
      independence.py
      signatures.py
      trust_store.py
      write_boundary.py
    status/
      reducer.py
      clocks.py
      staleness.py
    integrity/
      manifests.py
      references.py
      canon_binding.py
      component_attestation.py
    adapters/
      hwsctl.py
      tranchectl.py
      ehs.py
      world_runtime.py
      actual_store.py
      canon_store.py
      governance_store.py
      qualification_store.py
      json_projection.py
    audit/
      receipts.py
      append_log.py
    exports/
      evidence_bundle.py

  src/dotnet/ElbaWorld.ControlCenter/
    ElbaWorld.ControlCenter.sln
    src/ElbaWorld.ControlCenter/
      ElbaWorld.ControlCenter.csproj
      packages.lock.json
      App.xaml
      App.xaml.cs
      Shell/
        ShellWindow.xaml
        ShellWindow.xaml.cs
        ShellViewModel.cs
        NavigationRegistry.cs
      Views/
        OverviewView.xaml
        OperationsView.xaml
        WorldExplorerView.xaml
        EntityExplorerView.xaml
        TimelineCausalityView.xaml
        BranchUncertaintyView.xaml
        SourcesObservationsView.xaml
        ResearchClaimsView.xaml
        ReviewProductsView.xaml
        GovernanceQualificationView.xaml
        ProvenanceIntegrityView.xaml
        DiagnosticsSettingsView.xaml
      ViewModels/
        ViewModelBase.cs
        OverviewViewModel.cs
        OperationsViewModel.cs
        WorldExplorerViewModel.cs
        EntityExplorerViewModel.cs
        TimelineCausalityViewModel.cs
        BranchUncertaintyViewModel.cs
        SourcesObservationsViewModel.cs
        ResearchClaimsViewModel.cs
        ReviewProductsViewModel.cs
        GovernanceQualificationViewModel.cs
        ProvenanceIntegrityViewModel.cs
        DiagnosticsSettingsViewModel.cs
        Dialogs/
          CommandConfirmationViewModel.cs
          PackageValidationViewModel.cs
          ArtifactVerificationViewModel.cs
          EvidenceAdmissionViewModel.cs
          ResearchQuestionViewModel.cs
          ActivityPlanViewModel.cs
          AgentRunProvenanceViewModel.cs
          EvidenceItemViewModel.cs
          CitationBindingViewModel.cs
          CausalExplanationViewModel.cs
          CounterfactualComparisonViewModel.cs
          ProposalDetailViewModel.cs
          ReviewAssignmentViewModel.cs
          IndependenceAssessmentViewModel.cs
          ReviewReportViewModel.cs
          AdjudicationViewModel.cs
          SynthesisWorkbenchViewModel.cs
          RevisionWorkbenchViewModel.cs
          RevisionImpactViewModel.cs
          PermissionDecisionViewModel.cs
          ErrorDetailViewModel.cs
      Services/
        Contracts/
          IProjectStatusAggregator.cs
          IComponentIdentityService.cs
          IHwsReadService.cs
          IWorldReadService.cs
          IEntityReadService.cs
          ITimelineCausalReadService.cs
          IBranchReadService.cs
          IProposalQueryService.cs
          IEhsQueryService.cs
          IGovernanceReadService.cs
          IQualificationReadService.cs
          IProvenanceGraphService.cs
          IOperationsCommandGateway.cs
          ICanonDeliveryGateway.cs
          IEhsCommandGateway.cs
          IGovernancePackageGateway.cs
          IProposalCommandGateway.cs
          IArtifactExportService.cs
          IAuthorizationEvaluator.cs
          IIndependenceEvaluator.cs
          IWriteBoundaryPolicy.cs
          IIntegrityVerifier.cs
          IStalenessEvaluator.cs
          IAuditReceiptService.cs
          INavigationService.cs
          IDialogService.cs
        Transport/
          ControlPlaneClient.cs
          ProtocolHandshake.cs
          FrameCodec.cs
        Navigation/
          NavigationService.cs
        Presentation/
          StatusPresentationPolicy.cs
          CommandConfirmationService.cs
          ArtifactNavigationService.cs
      Models/
        Generated/
        Presentation/
      Controls/
        LaneRibbon.xaml
        ArtifactRefLink.xaml
        IntegrityBadge.xaml
        LoadStatePanel.xaml
        PermissionBadge.xaml
        CausalGraph.xaml
        ResolutionMatrix.xaml
      Accessibility/
      Localization/
        Strings.en-US.resx
        Strings.zh-CN.resx
      Themes/
    tests/
      ElbaWorld.ControlCenter.UnitTests/
        ElbaWorld.ControlCenter.UnitTests.csproj
        packages.lock.json
        StatusPresentationTests.cs
        LaneSeparationTests.cs
        CommandGateTests.cs
        CanonBindingTests.cs
        ViewModelStateTests.cs
      ElbaWorld.ControlCenter.ContractTests/
        ElbaWorld.ControlCenter.ContractTests.csproj
        packages.lock.json
        TransportProtocolTests.cs
        GeneratedContractTests.cs
      ElbaWorld.ControlCenter.AccessibilityTests/
        ElbaWorld.ControlCenter.AccessibilityTests.csproj
        packages.lock.json
        AccessibilityTests.cs
      ElbaWorld.ControlCenter.IntegrationTests/
        ElbaWorld.ControlCenter.IntegrationTests.csproj
        packages.lock.json
        ControlPlaneIntegrationTests.cs

  migrations/
    import-manifests/
      hws35-release.json
      hws35-wheel.json
      hws35-governance-acceptance.json
      hws35-windows-platform-qualification.json
      hws35-installed-runtime.json
      europe1890-day1-launch-package-v1.0.2.json
      europe1890-capability-v1.3.1.json
      europe1890-campaign-qualification-acceptance-v1.3.1.json
      europe1890-campaign-main-governance-review-v1.3.1.json
      europe1890-day1-launch-authority-v1.0.2.json
      europe1890-day1-main-governance-review-v1.0.2.json
      europe1890-day0-realization.json
      europe1890-canon-1891-02-checkpoint.json
      canon-1891-02-freeze-decision.json
      canon-timeline-1891-02.json
      canon-1891-02-publication-package.json
      europe1890-actual-1891-08.json
      hwsctl-base-qualification-v1.0.0.json
      hwsctl-policy-qualification-v1.1.0.json
      hwsctl-policy-activation-authority-v1.0.json
      hwsctl-policy-qualification-latch-v1.1.0.json
      hwsctl-policy-activation-evidence-v1.1.0.json
      hwsctl-current-source.json
      hwsctl-active-config.json
      tranchectl-current-source.json
      main-governance-standing-delegation-v1.0.json
      project-author-tranche-workflow-decision-v1.0.json
      main-governance-standing-delegation-addendum-v1.1.json
      official-local-continuation-authority-qualification-v1.0.json
      tranche-1891-03-08-parent-authority.json
      tranche-1891-03-08-terminal-state.json
      ehs-v1.0.0.json
      source-ecology-v1.0.0.json
      ehrp-1891-01-02-v1.0.0.json
      control-center-v1.2.0.json
    mappings/
      europe1890-legacy-id-map.json
      europe1890-country-entity-facets.json
      europe1890-actor-agency-map.json
      europe1890-relation-map.json
      ehs-v1-object-map.json
    plans/
      europe1890-hws35-to-world-v3.json
      ehs-v1-to-ehs-v3.json
      control-center-v1.2-to-v3.json

  runtime/
    scratch/
      protected-imports/
      install-rehearsal/

  tests/python/
    conftest.py
    unit/world/
      test_authority_supersession_resolution.py
      test_world_state_referential_closure.py
      test_unknown_zero_absent_semantics.py
      test_entity_lifecycle_atomicity.py
      test_lineage_and_inheritance_balance.py
      test_office_succession_actor_rebinding.py
      test_actor_memory_affects_decision.py
      test_actor_truth_access_denied.py
      test_federate_read_projection.py
      test_federate_write_ownership.py
      test_scheduler_topological_invariance.py
      test_feedback_nonconvergence_rollback.py
      test_process_survives_checkpoint.py
      test_conservation_and_residual_accounts.py
      test_resolution_evidence_ceiling.py
      test_resolution_hysteresis.py
      test_resolution_roundtrip_and_loss_ledger.py
      test_global_boundary_no_silent_zero.py
      test_branch_identity_and_lane_isolation.py
      test_rng_address_stability_under_roster_change.py
      test_source_observation_evidence_chain.py
      test_multiclock_nonconflation.py
      test_harm_responsibility_uncertainty.py
    unit/ehs/
      test_evidence_admission.py
      test_claim_content_binding.py
      test_claim_policy_language.py
      test_structural_reviewer_independence.py
      test_immutable_submission.py
      test_agent_model_tool_provenance.py
      test_dependency_staleness_propagation.py
      test_revision_supersession.py
      test_ehs_cannot_control_simulation.py
      test_ehs_static_dependency_has_no_hws_adapter.py
      test_harm_review_gate.py
    unit/control/
      test_present_state_independent_clocks.py
      test_stale_declaration_detection.py
      test_default_deny_commands.py
      test_write_boundary.py
      test_doctor_source_drift.py
      test_canon_exact_binding.py
      test_canon_package_trust_mutation_zero_writes.py
      test_ehs_unavailable_does_not_block_run.py
      test_successor_tranche_admission_excludes_ehs.py
      test_nonexecution_profile_does_not_block_run.py
      test_protocol_framing.py
      test_route_catalog_completeness.py
      test_proposal_gateway_kind_isolation.py
    contract/
      test_schema_catalog.py
      test_valid_fixtures.py
      test_invalid_fixtures.py
      test_cross_language_contract_examples.py
      test_dependency_lock_identity.py
    migration/
      test_protected_source_hashes.py
      test_europe1890_mapping_completeness.py
      test_europe1890_path_preservation.py
      test_legacy_projection_equivalence.py
      test_ehs_v1_import.py
      test_migration_forward_and_rollback.py
    integration/
      test_legacy_hws35_adapter.py
      test_world_to_observation_to_ehs.py
      test_ehs_review_to_product.py
      test_control_plane_end_to_end.py
      test_gui_protocol_end_to_end.py
      test_actual_canon_ehs_lane_isolation.py
    reproducibility/
      test_legacy_replay_regression.py
      test_v3_deterministic_repeat.py
      test_checkpoint_resume_equivalence.py
    long_horizon/
      test_century_entity_ecology.py
      test_century_resolution_transitions.py
      test_century_process_and_archive_continuity.py
    fixtures/
      synthetic-world/
      migrated-europe1890/
      ehs-workflows/
      authority/

  evidence/
    imports/
    contracts/
    migrations/
    tests/
    conformance/
    reproducibility/
    qualification-candidates/
    builds/
    release/
    EVIDENCE_INDEX.json

  tools/
    verify_controlling_inputs.py
    verify_protected_paths.py
    import_protected_artifacts.py
    migrate_europe1890_hws35_to_v3.py
    migrate_ehs_v1_to_v3.py
    validate_migration_roundtrip.py
    generate_schema_models.py
    architecture_conformance.py
    rehearse_migration.py
    run_nonofficial_e2e.py
    generate_evidence_index.py
    verify_release_candidate.py
    generate_dependency_locks.ps1
    verify_dependency_locks.py

  packaging/windows/
    ElbaWorld.ControlCenter.Installer.wixproj
    Package.wxs
    build_installer.ps1
    verify_installer.ps1

  docs/
    architecture/
    migration/
    operations/
    qualification/
    rollback/
```

Dependency identity is fixed by tracked lock files, not by a successful ambient restore. `uv.lock` is the sole Python dependency lock and is generated only with `uv lock`; CI/release checks use `uv lock --check` and `uv sync --frozen --all-extras`. `global.json` pins the .NET SDK, `Directory.Packages.props` pins centrally managed package versions, and every .NET project carries its own `packages.lock.json`, generated with locked-package support and checked by `dotnet restore --locked-mode`. `tools/generate_dependency_locks.ps1` is an explicit maintainer action that produces a reviewed lock-change diff; `tools/verify_dependency_locks.py` rejects missing, stale, untracked or mutually inconsistent locks. Release evidence records each lock hash and the restored dependency closure.

The Windows installer source is the tracked `packaging/windows/ElbaWorld.ControlCenter.Installer.wixproj` project and its `Package.wxs`; build and verification entry points are the adjacent PowerShell scripts. Their default and Round-2-only target is the ignored `runtime/scratch/install-rehearsal/` tree. Producing an installable candidate and rehearsing install/uninstall/rollback in that isolated tree does not authorize or perform a production install, application-pointer switch or activation.

`Models/Generated` is generated only from `contracts/v3`; hand-written authority semantics must not be placed in generated DTOs. The selected OS-protected local transport is a GUI-owned `elba_control` child process using standard input/output. Each frame is a four-byte unsigned big-endian payload length followed by one UTF-8 JSON object; the maximum frame is 16 MiB. Requests include request/correlation IDs, method, contract version, snapshot token, principal-context reference, deadline and payload, and retain the versioned method/path semantics of the local `/api/v3` contract. Malformed, oversized or incompatible frames terminate the session with zero domain writes; commands are never automatically retried. This is the non-network implementation of the specification's OS-protected loopback option. If a later deployment enables authenticated HTTPS loopback, it is a second transport adapter over the same handlers and command envelopes, not a different authority path.

## 4. Legacy imports and migration boundary

### 4.1 Exact initial import subjects

At minimum, import and verify these inputs through `tools/import_protected_artifacts.py`. Every relative source below is resolved against `D:\ELBA_WORLD`; directory subjects are imported from a deterministic, path-sorted manifest rather than from filesystem enumeration order.

| Subject | Protected source | Expected SHA-256 / binding | Local authority/runtime provenance |
|---|---|---|---|
| HWS 3.5 release archive | `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip` | `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` | Sealed legacy HWS release identity; external legacy dependency, never an editable Round-2 source tree |
| HWS wheel | `HWS/sources/hws350/HWS_3.5.0_RELEASE/dist/hws32-3.5.0-py3-none-any.whl` | `466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2` | Installable HWS 3.5.0 payload; the only HWS package installed into the Round-2-local environment |
| HWS governance acceptance | `HWS/sources/run001_attempt3/00_AUTHORITY/HWS_3.5.0_GOVERNANCE_ACCEPTANCE.json` | `792ee6e0a2f62d664be36b469c304c3ffd1683acc9f27d3ed9b2eddca7eb091c` | Local governance acceptance evidence for the legacy HWS release; imported as authority evidence, not as V3 qualification |
| Windows execution-platform qualification | `HWS/governance/EUROPE1890_WINDOWS_EXECUTION_PLATFORM_QUALIFICATION_v1.0.0.json` | `bd6c6d2d8622767f62a9842ecdca3c17ff517017d5bee3571b8df41bb0aace32` | Qualified legacy `EUROPE1890_WINDOWS_EXECUTION_PROFILE_V1`; no qualification inheritance to a Round-2 runtime |
| Installed production Python identity | `HWS/envs/europe1890-win31210/Scripts/python.exe` | `0b471133e110cfb53a061cad528ce8e517d7b9ac41a0a396c39ad795a487fc14` | Runtime-loaded production interpreter evidence only; never executed, changed or used as the Round-2 development environment |
| Day-1 launch archive | `HWS/authoritative/sealed/ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip` | `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c` | Sealed historical Day-1 execution dependency |
| Europe capability | `HWS/sources/day1_launch_v1.0.2/baseline/ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip` | `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d` | Europe-1890 capability subject accepted for the historical campaign; not a global-coverage claim |
| Campaign qualification acceptance | `HWS/sources/run001_attempt3/00_AUTHORITY/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.1.json` | `7d640de0bd13fa1742080aacd22023c3aebce67a20b50ca978698eaaa4370b8b` | Local acceptance edge for the v1.3.1 campaign capability |
| Campaign main-governance review | `HWS/sources/run001_attempt3/00_AUTHORITY/EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1_MAIN_GOVERNANCE_REVIEW.json` | `23946006b075675e9f2df5832feaec5c64c8a7ce3fea0b9ebe6d056b0e3b56e0` | Historical main-governance review evidence for the campaign candidate |
| Day-1 launch authority | `HWS/sources/run001_attempt3/00_AUTHORITY/EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.2.json` | `203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a` | Historical launch authority for the exact Day-1 subject; not reusable for a Round-2 run |
| Day-1 main-governance review | `HWS/sources/run001_attempt3/00_AUTHORITY/EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2_MAIN_GOVERNANCE_REVIEW.json` | `2553a8e517dd4c2d99adfe286798d6589aecbcd549feed2f8ed54291f1da87b4` | Historical main-governance review evidence for the launch package |
| Day-0 realization | `HWS/sources/day1_launch_v1.0.2/realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json` | `7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd` | Immutable legacy initial state used by the Europe-1890 projection/migration rehearsal |
| February Canon checkpoint | `HWS/sources/canonical_1891_02/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json` | `64037d67e79287017f658a2970d8eaec3e888d4b07f9f75df64cd1de77c86e70` | Exact local Canon continuation head through February; independent from the August Actual execution frontier |
| February Freeze/Canon decision | `Governance/Monthly/1891_02/ELBA_WORLD_FEBRUARY_1891_FREEZE_GATE_MAIN_GOVERNANCE_DECISION_v1.0.json` | `17d353c44ff1591d494d9ec4cdd91d91d64dcad14669fb551418a48296bd52e1` | Exact local governance decision binding the February Canon frontier; Canon is displayed only through this decision and its exact subject references |
| February canonical timeline | `History/CanonicalTimeline/ELBA_WORLD_CANONICAL_TIMELINE_1891_02_v1.0.json` | `d5764a86ad77dae0e05f91354232190adb396ce759c746d9558ba9b05b52f44e` | Current local Canon timeline/index projection through February; never used as execution authority |
| February Canon publication package | `Archive/CanonicalReleases/1891_02/ELBA_WORLD_1891_02_CANON_PUBLICATION_PACKAGE_v1.0.zip` | `7ac39753d860614824b667da287a6d3ab87e0f25fc92abe732380010391e74e4` | Immutable local Canon release evidence for compatibility projections |
| Latest Actual checkpoint | `HWS/official_runs/hwsctl/ELBA1890_TRANCHE_1891_03_08_001_1891_08_M06/output/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json` | `2af580449ccb623ef29aece11a67abedf30e76bde73fa1e7e1d6bc1e1c5d4fde` | August execution frontier checkpoint; remains legacy Actual and is only a parent of a nonofficial derived candidate |
| Latest Actual state | `HWS/official_runs/hwsctl/ELBA1890_TRANCHE_1891_03_08_001_1891_08_M06/output/EUROPE1890_DAY1_POST_BATCH_STATE.json` | File SHA `948fb1489743f743c62f3a834a2cf82fa16dfc1f3265ed0adabcb7c166f6cd19`; canonical state hash `57630f0e8781274d8b34e1d5c0796ebcd8236dc727ee7e60aee28f552ed4b32b` | August execution-frontier state evidence; Canon is not inferred from this month or path |
| Controller base qualification | `HWS/governance/EUROPE1890_HWSCTL_CONTROLLER_QUALIFICATION_v1.0.0.json` | Artifact SHA `1293f369282e1e7e70227ea1ad92101da35bef70840c57ab07000ca56e6f71d2`; declares controller version `1.0.0` and qualification fingerprints but contains no source/project-inventory digest | Narrow v1.0 technical qualification evidence; it must not by itself be represented as a byte binding or as qualification of the live 40-file tree |
| Controller v1.1 policy qualification | `HWS/governance/EUROPE1890_HWSCTL_OFFICIAL_MODE_POLICY_QUALIFICATION_v1.1.0.json` | Artifact SHA `babbc604da1e898ddc086013485b7e50c622704d0e9beece25bd1a45f2053d75`; qualified policy-module SHA `2e7679566b1deedd7aeb53cd1433bf5057b35aa9ae543f0f8f641ef4903509db` | Policy-specific qualification chained to the predecessor subject |
| Controller v1.1 activation authority | `HWS/governance/ELBA_WORLD_HWSCTL_V1_1_OFFICIAL_MODE_POLICY_ACTIVATION_AUTHORITY_v1.0.json` | `ca9f6bef6e658a761928c606e7a12046d2c174f9d332e0f9b49e2633a8ce5cd8` | Exact activation-authority artifact required by the qualified policy chain |
| Controller v1.1 qualification latch | `HWS/governance/HWSCTL_OFFICIAL_MODE_POLICY_QUALIFICATION_LATCH_v1.1.0.json` | `7a13a65e19a6bbccd7ff3e4c11e66ee407104b519f424112c4f08b5d71c60bf9` | Latch binding the exact policy qualification; not a generic successor clause |
| Controller v1.1 activation evidence | `HWS/evidence/qualification/HWSCTL_V1_1_OFFICIAL_MODE_ACTIVATION_EVIDENCE.zip` | ZIP SHA `69432ca2740ac31b724390938117013f5f98e90c50554d5f52ea2c3ec348f014`; evidence entry `HWSCTL_V1_1_PROJECT_INVENTORY.json` SHA `b7687b15acbba58c0934db918530048357323dc243bf71b6c25d3742f2e909a3`, declaring 41 files | Evidence ZIP, policy qualification, activation authority and latch together preserve the inventory-evidenced 41-file predecessor identity. The ZIP contains the inventory, not the 41 source payloads; importing it validates the exact inventory/hash list as historical evidence and does not claim to reconstruct each predecessor member byte from this ZIP alone. The inventory digest is attributed to this evidence, not to the base qualification JSON. |
| Current controller source | `HWS/controller/hwsctl/` | `PROJECT_INVENTORY.json` SHA `a2a1a08440607eaa119efbbf79e84687c22dbd63a6de4b0d9c7c0695a93e8f7d`; 40 managed files; current `official_policy.py` SHA `b936785ec5c4b9fd0fa11a89a30ce452318b6cd15d830b3ce34bfe5b532824c3` | Runtime-loaded current subject; distinct from the qualified 41-file predecessor and not imported as a qualified successor |
| Active controller config | `HWS/config/hwsctl/europe1890.json` | `e0c395bc146e2922b321cc0eda426293c708a699db7042c3591f8360750daf52` | Current production configuration evidence; configuration state does not confer authority |
| Legacy tranchectl source | `HWS/tools/tranchectl/tranchectl.py` | `3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253` | Historical controller/evidence subject with EHS and Source Ecology prerequisites; read-only evidence, never the successor admission implementation |
| Main-governance standing delegation | `HWS/governance/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0.json` | `46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6` | Base delegation evidence in the historical tranche authority chain |
| Project-author tranche workflow decision | `Governance/Methodology/Tranche/ELBA_WORLD_PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_v1.0.json` | `5b936557be36b6a3d7511ec7a74a80ba815fc732a7ee9a477824ea5a3a4f80ac` | Project-author decision referenced by the parent tranche authority |
| Standing-delegation tranche addendum | `Governance/Methodology/Tranche/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_ADDENDUM_v1.1.json` | `90d98016f479ba74e28b04ba8690b52adc253c056305618388c73e3985c4c844` | Addendum explicitly referenced by the parent tranche authority |
| Local continuation qualification | `HWS/governance/ELBA_WORLD_OFFICIAL_LOCAL_CONTINUATION_AUTHORITY_QUALIFICATION_v1.0.json` | `0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f` | Historical continuation qualification in the tranche provenance chain; it does not self-authorize a Round-2 run |
| March-August parent tranche authority | `HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_AUTHORITY.json` | `0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f` | `ACTIVE_SINGLE_USE_SCOPED_TRANCHE_AUTHORITY` historical artifact whose recorded prerequisites remain evidence and are not rewritten into successor policy |
| March-August tranche state | `HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_STATE.json` | `1542f96a8fbdbab5e2d381fcb645883bb834f0ef4a13bd76ffc83cc98db7d27e` | Historical `TERMINAL_PASS` state ending at August 1891 and pending separate Canon review; not a reusable admission token |
| EHS 1.0.0 | `EHS/v1.0.0/` | Verify all 35 manifest-bound members and record the manifest hash | Legacy epistemic/research input; never an execution-admission dependency |
| Source Ecology | `EHS/baselines/source_ecology/Europe-1890/v1.0.0/` | Verify all 37 manifest-bound members and record the manifest hash | Legacy research/source input; never a successor execution-admission dependency |
| EHRP pilot | `EHS/research/pilots/evidence_horizon/1891-01_02/v1.0.0/` | Verify all 33 manifest-bound members and retain its qualified research-pilot scope | Qualified only in its recorded research-pilot scope |
| Control Center source | `HWS/apps/HWSControlCenter/src/v1.2.0/` | Verify all 19 `SOURCE_INVENTORY.json` entries | Preserved source/product reference for side-by-side GUI migration |

The importer must:

1. resolve the protected source and destination paths;
2. reject sources outside the declared allow-list and destinations outside the Round-2 workspace;
3. hash before copy;
4. compare to expected hash or manifest;
5. copy atomically into ignored `runtime/scratch/protected-imports/<manifest-id>/<content-sha256>/`;
6. hash after copy;
7. emit a tracked append-only import manifest under `migrations/import-manifests/` with original path, scratch copied path, size, hash, authority/status interpretation, license reference, provenance/source-chain references, import time, tool version and Git commit; any unavailable license or provenance element is recorded as `UNKNOWN` with a reason and is never silently omitted;
8. verify that `runtime/scratch/` is ignored and that no protected byte, unpacked source tree, virtual environment, generated state or scratch receipt is staged;
9. fail closed on any mismatch.

Tracked `migrations/` content is limited to `import-manifests/`, `mappings/` and `plans/`. Import and migration executables live under `tools/`; protected byte copies live only under ignored `runtime/scratch/protected-imports/`. HWS 3.5 is installed only from the verified scratch copy of the wheel into a Round-2-local virtual environment. The production environment under `HWS/envs` is never executed, modified or used as a development target.

### 4.2 State migration semantics

- Existing Day-0, January–August Actual, February Canon, EHS and run identities remain immutable.
- V3 migration creates a derived checkpoint with a new schema, world, branch and baseline identity and an exact parent checkpoint reference.
- No migration changes an old state file, event chain, manifest or qualifier.
- Every legacy field maps to a V3 value, a preserved opaque extension, or an explicit loss/unknown entry. Silent discard is a test failure.
- Existing country IDs remain stable aliases but map to distinct polity/state/government/regime/sovereignty/territory facets.
- Existing actor slots map to time-bounded agency episodes. The migration does not claim that the old actor was already a fully evolving V3 agent.
- Missing pre-migration global history is recorded as `LATENT_UNKNOWN` or `OMITTED_UNRESOLVED`; it is not backfilled with invented events.
- Current Europe-1890 world data remains traceable to its capability hash. New low-resolution global presence is a new capability subject, not a reinterpretation of the old ZIP.
- EHS v1 records import as source-bound legacy methodology/evidence objects with limited claim scope. Import does not promote them to a V3 product or grant reviewer independence retroactively.
- The current Control Center is preserved as a rollback/reference product. V3 is built and packaged side by side.

### 4.3 HWS disposition

Keep untouched and reuse by hash-bound adapter:

- event hashing and patch primitives;
- legacy checkpoint/replay;
- counter-addressed RNG and RNG trace;
- scenario/realization/execution identity concepts;
- exact authorization/procedure arithmetic;
- specialist federates that pass V3 projection and contract tests.

Supersede only at the new top level:

- country-centric world ontology;
- fixed manually ordered federate roster as causal theory;
- unrestricted full-state reads;
- fixed country-bound actor slots;
- effort-only `ResolutionManager` semantics;
- incomplete source/observation boundary.

The sealed HWS package is never edited. `elba_world_runtime.adapters.hws35` makes it a legacy transition kernel under the V3 scheduler.

## 5. Dependency graph and work-package summary

```text
WP00 repository/import guard
  -> WP01 executable contracts
    -> WP02 identity/authority/storage foundation
      -> WP03 legacy imports, adapters and migrations
        -> WP04 minimum historical-world foundation (DEC-ARCH-003)
          -> WP05 global causal-presence boundary (DEC-ARCH-004)
            -> WP06 dynamic multi-resolution (DEC-ARCH-005)
              -> WP07 evolving historical agency (DEC-ARCH-006)
                -> WP08 entity lifecycle and lineage (DEC-ARCH-007)
                  -> WP09 political-order facets and continuity (DEC-ARCH-008)
                    -> WP10 populations, identities and language (DEC-ARCH-009)
                      -> WP11 causal processes, scheduler and time (DEC-ARCH-010)
                        -> WP12 uncertainty and branch identities (DEC-ARCH-011)
                          -> WP13 trace/source/observation/evidence boundary (DEC-ARCH-012)
                            -> WP14 complete EHS V3 and governed Agents (DEC-ARCH-013)
                              -> WP15 control plane and authority-safe commands
                                -> WP16 complete Control Center GUI
                                  -> WP17 full migration rehearsal and end-to-end integration
                                    -> WP18 conformance, reproducibility and qualification candidates
                                      -> WP19 release candidate, rollback package and activation handoff
```

The WP04→WP11 chain is the binding completion order for the true-dependency sequence `DEC-ARCH-003 -> 004 -> 005 -> 006 -> 007 -> 008 -> 009 -> 010`. A later package may prepare non-acceptance scaffolding for parallel development, but it cannot merge its acceptance commit or create its completion tag until every predecessor shown above is accepted. Cross-cutting DEC-ARCH-014/016 obligations apply where named without changing this true-dependency order. Parallel implementation is allowed only inside a work package after its dependencies are merged. Contract and fixture changes that affect another package require a new schema version and cross-package tests; do not silently edit a shared schema to make a local test pass.

## 6. Work packages

### WP00 — Repository scaffold, protected-input guard and imports

**Objective:** Establish the complete build/test skeleton, deterministic tooling and content-addressed legacy import boundary.

**Architecture:** META-ARCH-001; enabling work for all decisions.

**Inputs:** `WORKSPACE_POLICY.md`, controlling Resolution hashes, protected legacy subjects in section 4.

**Implement:**

- root `pyproject.toml`, `.editorconfig`, `Directory.Build.props`, package/test discovery and lint/type settings;
- pinned `uv.lock`, `global.json`, `Directory.Packages.props` and per-project `packages.lock.json` files, plus explicit lock generation/check tooling;
- the directory skeleton in section 3;
- `tools/verify_controlling_inputs.py` and `tools/verify_protected_paths.py`;
- import tooling plus tracked manifests, mappings and plans; verified legacy byte copies exist only beneath ignored `runtime/scratch/protected-imports/`;
- canonical import receipt and evidence-index format.

**Tests:** `test_protected_source_hashes.py`, write-boundary negative tests, import tamper/mismatch/partial-copy tests.

**Acceptance:**

- all expected hashes and manifests pass;
- a one-byte mutation, path traversal, junction escape or protected destination is rejected with zero destination writes;
- HWS wheel installs only into a workspace-local environment;
- frozen Python and locked-mode .NET restores resolve exactly the tracked lock files, and a stale/missing lock fails before build;
- repository has no build/cache products, protected byte copies, unpacked legacy trees or scratch receipts staged;
- `evidence/imports/import-summary.json` binds every imported artifact, including license and provenance/source-chain references or explicit `UNKNOWN` plus reason.

**Commit:** `chore(round2): establish verified imports and build skeleton`  
**Tag:** `round2/wp00-imports-complete`  
**Rollback:** branch from the verified policy HEAD `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8` (with `5d7f214aa81713e034127ea7a1b3341b447ce4fe` retained as the earlier immutable rollback point); remove only derived workspace copies through a reviewed revert, never source artifacts.

### WP01 — Executable V3 contracts and cross-language models

**Objective:** Make every approved cross-layer concept a versioned, validating contract before component code depends on it.

**Architecture:** META-ARCH-001; DEC-ARCH-001–017.

**Inputs:** final engineering and GUI specifications; schema names in section 3.

**Implement:**

- JSON Schema 2020-12 catalog with stable `$id`, semantic version, compatibility and deprecation metadata;
- canonical JSON and content-hash rules;
- valid and invalid fixtures for every schema;
- Python model generation/validation and .NET DTO generation;
- invariant catalog for rules that cannot be expressed in JSON Schema;
- sealed `ProposalEnvelope` plus exact resolution-change, entity-change and branch-intervention payload variants, with command/kind/schema/store invariants;
- protocol handshake containing schema catalog hash and component identity.

**Tests:** all `tests/python/contract`; generated .NET serialization fixtures; unknown/zero/absent, time, identity, authority and cross-reference negative cases.

**Acceptance:**

- every schema has at least one valid and one targeted invalid fixture;
- Python and .NET canonical examples round-trip to identical semantic content and artifact hash;
- incompatible schema versions fail during handshake;
- no component defines a private duplicate of a shared identity, authority, lane, qualification, claim, world or protocol object.

**Evidence:** `evidence/contracts/schema-catalog-validation.json`, cross-language fixture hashes and compatibility matrix.

**Commit:** `feat(contracts): implement complete V3 contract catalog`  
**Tag:** `round2/wp01-contracts-complete`  
**Rollback:** revert this commit and any generated-model commit together; return to `round2/wp00-imports-complete`.

### WP02 — Identity, authority, provenance and append-only persistence

**Objective:** Implement the shared substrate that prevents current-state, authority, qualification and data-lane conflation.

**Architecture:** META-ARCH-001; DEC-ARCH-001, 002, 011, 012, 015, 017.

**Implement:**

- content-addressed object store with atomic write, fsync/rename, hash verification and immutable object paths;
- append-only event/audit logs and rebuildable SQLite query projections;
- integrated baseline/component/branch/artifact identities;
- authority/supersession graph resolver using subject, scope, valid time, transaction time and explicit supersession;
- `ED25519/JCS-SHA256/v1` signature verification and immutable trust-policy evaluation, including signing-time revocation and delegation checks;
- independent clocks for execution, Canon, EHS, tranche, source, observation, publication and display state;
- typed qualification envelope/profile registry with non-transitive status;
- stale-declaration evaluator that never selects status only by filename or mtime.

**Tests:** authority graph cycles, ambiguous successors, stale snapshots, projection rebuild, interrupted write recovery, hash mismatch, independent frontier clocks and qualification non-transitivity.

**Acceptance:**

- August Actual, February Canon, February EHS and tranche-review frontiers can coexist in one status snapshot without a merged `current_month`;
- embedded HWS candidate declarations and later detached acceptance resolve correctly without deleting historical text;
- every derived projection can be discarded and rebuilt from immutable objects/logs;
- no qualification status grants Canon, truth, execution or publication authority.

**Evidence:** `evidence/conformance/meta-authority-state-conformance.json`.

**Commit:** `feat(platform): add identity authority provenance and durable stores`  
**Tag:** `round2/wp02-platform-foundation-complete`  
**Rollback:** open a recovery branch from `round2/wp01-contracts-complete`; stores created by tests are disposable workspace artifacts.

### WP03 — Legacy imports, adapters and migration preflight

**Objective:** Preserve HWS 3.5, Europe-1890, EHS 1.0 and Control Center identity while preparing strict V3 compatibility boundaries; full migration execution and domain acceptance occur only after the ordered world packages.

**Architecture:** META-ARCH-001; enabling contracts for DEC-ARCH-002, 003, 006–008, 010, 012, 015, 017. This package is preparatory and does not complete any DEC-ARCH-003–010 dependent effect.

**Implement:**

- the complete `elba_world_runtime.adapters.hws35` package: kernel identity, country/actor projection, federate adapter, event/effect bridge, RNG compatibility, checkpoint bridge and diagnostics;
- legacy federate read projection and staged-write validation;
- draft-complete Europe entity/facet/agency/relation mappings, each validated for source coverage but not yet accepted as migrated world behavior;
- deterministic migration plan and dry-run fixture generator for the August checkpoint; the integrated derived V3 candidate is produced only in WP17;
- EHS v1 import adapter with source hashes, limited status and no retroactive independence;
- Control Center v1.2 source/product import manifest and side-by-side migration plan;
- an evidence-only controller comparison that preserves the qualified 41-file predecessor and current 40-file subject as different identities; no `hwsctl` repair, rebinding or inherited qualification;
- forward/rollback/readability receipts.

**Tests:** import/mapping contract tests, installed-vs-wheel source parity, adapter fixture projection, old replay regression, read/write violation, unmapped field, opaque extension and migration-plan interruption. Integrated migration/replay equivalence remains a WP17 acceptance.

**Acceptance:**

- source artifacts remain byte-identical;
- every legacy state path has an explicit mapping outcome;
- every draft mapping resolves to a source path and target contract or explicit loss/unknown disposition;
- old replay retains its original event/final-state hashes;
- adapter rejects an undeclared HWS read/write and never commits a partial effect;
- the migration plan identifies source checkpoint hash, capability hash, schema hash, tool hash, proposed loss ledger and proposed new branch/baseline identity;
- all generated fixtures and plans are explicitly nonofficial and do not claim migrated-world acceptance;
- the current controller is never labeled a qualified successor merely because it operates or shares 36 files with the predecessor.

**Evidence:** `evidence/migrations/europe1890-hws35-mapping-preflight.json`, `ehs-v1-import.json`, `legacy-replay-regression.json`.

**Commit:** `feat(migration): add hash-bound legacy adapters and migration preflight`  
**Tag:** `round2/wp03-legacy-preflight-complete`  
**Rollback:** do not reverse-migrate into protected files; discard derived objects or select the original legacy baseline by identity.

### WP04 — Minimum historical-world foundation

**Objective:** Complete the DEC-ARCH-003 minimum historical-world substrate before any dependent global, resolution, agency, lifecycle, population or scheduler claim is accepted.

**Architecture:** DEC-ARCH-003; cross-cutting semantic and harm constraints from DEC-ARCH-014/016 apply but are not accepted here as dependent operational effects.

**Implement:**

- typed world-state root with stable identities for person, office, institution, organization, faction, movement, population/community, polity, state, government, regime, sovereignty claim, territory, treaty/commitment, network, process, infrastructure/material system and aggregate external system;
- extensible entity-kind registration so future forms do not require changing core identity semantics;
- typed relations, temporal validity, unknown/absent/zero distinctions, referential closure, provenance and evidence ceilings;
- separately owned spatial, temporal, material, institutional, informational and political predicates;
- versioned semantic vocabulary/assertion substrate and typed harm-process substrate sufficient to prevent silent category or affected-population loss;
- immutable world identity, capability identity, branch identity and checkpoint binding.

**Tests:** minimum-worldhood contract, entity/relation referential closure, unknown/absent/zero semantics, temporal validity, future-kind registration, semantic provenance and harm-substrate preservation.

**Acceptance:**

- every active entity/relation resolves inside the exact world identity and valid interval;
- the store can represent every required entity class without treating country as the ontology root;
- zero is never inferred from absent or unresolved data;
- semantic assertions and harm-bearing records preserve perspective, provenance and evidence ceiling;
- no DEC-ARCH-004–010 acceptance claim is emitted by this package.

**Evidence:** `evidence/conformance/minimum-historical-world.json`.

**Commit:** `feat(world): implement minimum historical world foundation`  
**Tag:** `round2/wp04-minimum-world-complete`  
**Rollback:** select the pre-WP04 schema/runtime identity; derived V3 objects remain content-addressed and readable by their recorded version.

### WP05 — Global causal-presence boundary

**Objective:** Complete DEC-ARCH-004 global causal presence after the minimum world exists and before any resolution or agent acceptance.

**Architecture:** DEC-ARCH-004; true dependency `WP04 / DEC-ARCH-003`.

**Implement:**

- versioned global identity and coverage resources;
- domain graphs for diplomacy, security, trade, finance, migration, resources, environment/disease, infrastructure/technology, information/media and transnational networks;
- `INTERNAL`, `ADAPTER`, `AGGREGATE`, `LATENT` and `EXOGENOUS` representation classes;
- explicit import/export, reciprocal effect and residual interfaces at every model boundary;
- no-silent-zero and causal-boundary validation.

**Tests:** domain coverage, reciprocal boundary effects, roster omission, Qing/Japan/Korea explicit representation, conservation/residual accounting and unrelated-region causal influence.

**Acceptance:**

- every required domain has a coverage manifest and no absent edge is interpreted as zero;
- every materially relevant external path ends in an internal node, adapter, aggregate, latent system or explicit exogenous/residual interface;
- Qing/China, Japan, Korea/Joseon and other previously silent major regions have explicit identity and boundary treatment without implying maximum resolution;
- Europe is a focal configuration, not the ontology root;
- the `round2/wp04-minimum-world-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/global-causal-presence.json` and boundary-residual report.

**Commit:** `feat(world): implement global causal presence boundaries`  
**Tag:** `round2/wp05-global-presence-complete`  
**Rollback:** select `round2/wp04-minimum-world-complete`; retain immutable coverage evidence.

### WP06 — Dynamic multi-resolution

**Objective:** Complete DEC-ARCH-005 resolution semantics only after global causal boundaries are accepted.

**Architecture:** DEC-ARCH-005; true dependencies `WP04–WP05 / DEC-ARCH-003–004`.

**Implement:**

- per-entity/process/network resolution vector across temporal, spatial, actor, institutional, material, informational, causal and observational dimensions;
- evidence ceilings, causal-sufficiency measures, promotion/demotion rules, minimum dwell and hysteresis;
- retained invariants, latent backing, conservation rules and information-loss ledger;
- promotion through retained state or an explicit epistemic draw, never invented historical fact;
- demotion archive and reversible restoration where the profile requires it.

**Tests:** aggregate-to-detail promotion, evidence ceiling, hysteresis, demotion loss, resolution round-trip, conservation and boundary continuity.

**Acceptance:**

- resolution can promote/demote locally without changing immutable identity, lineage, commitments, active processes or semantic RNG addresses;
- promotion cannot exceed its evidence ceiling;
- demotion emits an auditable loss/archive record and refuses loss above the governed budget;
- coverage boundaries remain reciprocal at every supported resolution;
- the `round2/wp05-global-presence-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/dynamic-resolution.json` and promotion/demotion loss fixtures.

**Commit:** `feat(world): implement dynamic multi resolution`  
**Tag:** `round2/wp06-dynamic-resolution-complete`  
**Rollback:** select `round2/wp05-global-presence-complete`; never down-convert and overwrite a detailed checkpoint.

### WP07 — Evolving historical agency

**Objective:** Complete DEC-ARCH-006 evolving-agent semantics against the accepted world, coverage and resolution substrates.

**Architecture:** DEC-ARCH-006; true dependencies `WP04–WP06 / DEC-ARCH-003–005`; DEC-ARCH-014/016 constraints apply.

**Implement:**

- time-bounded agency episodes distinct from entity existence;
- mandates, goals/interests, constraints, belief, uncertainty, memory, relationships, strategic culture and action repertoire;
- perception and information-cutoff projections that deny hidden world truth;
- decision traces binding perceived inputs, remembered state, alternatives and selected action;
- agency gain/loss transitions without presupposing lifecycle or political continuity outcomes.

**Tests:** evolving belief/memory decisions, actor truth-access denial, perception staleness, constrained action repertoire and entity-without-agency.

**Acceptance:**

- a justified observation or memory change can change a decision while inaccessible hidden truth cannot;
- refreshing one perception never refreshes unrelated foreign knowledge;
- every agency episode binds exact entity, mandate, valid interval and evidence ceiling;
- the `round2/wp06-dynamic-resolution-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/evolving-historical-agency.json`.

**Commit:** `feat(world): implement evolving historical agency`  
**Tag:** `round2/wp07-agency-complete`  
**Rollback:** select `round2/wp06-dynamic-resolution-complete`; prior agency episodes remain immutable.

### WP08 — Entity lifecycle and lineage

**Objective:** Complete DEC-ARCH-007 lifecycle, transformation and allocation semantics after evolving agency is accepted.

**Architecture:** DEC-ARCH-007; true dependencies `WP02–WP07 / DEC-ARCH-002–006`; DEC-ARCH-014/016 constraints apply.

**Implement:**

- lifecycle commands/events for formation, activation, transformation, succession, split, merge, annexation, dissolution, representation and agency gain/loss;
- atomic lineage, territory, asset, liability, obligation, membership, authority and active-process allocation;
- invariant-preserving successor/predecessor edges and non-destructive history;
- office succession hooks that close/rebind affected agency episodes atomically.

**Tests:** all lifecycle transitions, allocation balance, lineage closure, office succession, interrupted transition and rollback.

**Acceptance:**

- lifecycle transitions commit every required facet or none;
- no active relation, process or agency episode points to a nonexistent or temporally invalid entity;
- splits/merges/successions balance all declared allocations and preserve predecessor history;
- the `round2/wp07-agency-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/entity-lifecycle-lineage.json`.

**Commit:** `feat(world): implement entity lifecycle and lineage`  
**Tag:** `round2/wp08-lifecycle-complete`  
**Rollback:** select `round2/wp07-agency-complete`; never rewrite an accepted lifecycle event.

### WP09 — Political-order facets and continuity

**Objective:** Complete DEC-ARCH-008 without collapsing polity, state, government, regime, sovereignty, territory or representation.

**Architecture:** DEC-ARCH-008; true dependencies `WP02–WP08 / DEC-ARCH-002–007`; DEC-ARCH-014/016 constraints apply.

**Implement:**

- independently versioned polity/state/government/regime/sovereignty/territory facets;
- recognition, representation, jurisdiction, control and claim relations;
- time-valid continuity/succession assertions with perspective, evidence and contestation;
- atomic political transition bundles integrated with lifecycle and agency.

**Tests:** government replacement without state dissolution, regime change, contested sovereignty, territorial transfer, recognition change and continuity conflict.

**Acceptance:**

- every political-order facet is independently queryable and may change on its own valid-time schedule;
- no name, country ID or territorial control silently proves legal/political continuity;
- contested continuity remains an assertion rather than an inferred fact;
- the `round2/wp08-lifecycle-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/political-order-continuity.json`.

**Commit:** `feat(world): implement political order facets and continuity`  
**Tag:** `round2/wp09-political-order-complete`  
**Rollback:** select `round2/wp08-lifecycle-complete`; prior political assertions remain immutable.

### WP10 — Populations, identities, language and migration networks

**Objective:** Complete DEC-ARCH-009 after political-order continuity is explicit.

**Architecture:** DEC-ARCH-009; true dependencies `WP04–WP09 / DEC-ARCH-003–008`; DEC-ARCH-014/016 constraints apply.

**Implement:**

- population/community, language, religious, class/estate, diaspora and overlapping identity assertions;
- time-valid membership, self-description and analyst/model category distinctions;
- demographic and migration-network state connected to territories, institutions, markets and harm processes;
- semantic compatibility and contested-category history without forced exclusivity.

**Tests:** overlapping identities, self-description versus model category, language change, diaspora network, migration causality, contested semantics and harm-attribution uncertainty.

**Acceptance:**

- population/community identity is never inferred solely from polity or territory;
- category changes preserve vocabulary history, compatibility mapping, evidence and perspective;
- migration and demographic paths participate in reciprocal causal boundaries;
- affected populations cannot disappear through aggregation or category revision;
- the `round2/wp09-political-order-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/population-identity-language.json`.

**Commit:** `feat(world): implement populations identities and migration networks`  
**Tag:** `round2/wp10-populations-complete`  
**Rollback:** select `round2/wp09-political-order-complete`; preserve prior population and semantic revisions.

### WP11 — Historical causality, processes, scheduler and time

**Objective:** Complete DEC-ARCH-010 only after DEC-ARCH-003–009 are accepted, replacing incidental list ordering with declared deterministic composition.

**Architecture:** DEC-ARCH-010; true dependencies `WP04–WP10 / DEC-ARCH-003–009`; DEC-ARCH-015 remains a later continuity acceptance obligation.

**Implement:**

- first-class events, persistent processes, structures and causal effects with mechanism, lag, scale, uncertainty and conservation/residual accounts;
- multi-cadence event/process queue and exact effective/transaction times;
- federate declarations for reads, writes, dependencies, inputs/outputs, owned process types and emitted events;
- immutable read snapshots, projected reads, staged effects, deterministic validation/commit and rollback;
- causal dependency graph and deterministic topological execution;
- explicit feedback groups with solver, tolerance, maximum iterations and non-convergence failure;
- checkpoint/resume of pending/delayed processes;
- execution manifest binding component order, graph, solver, schema/model/config and random-address policy.

**Tests:** read/write enforcement, topology invariance, order-sensitive dependency declaration, feedback convergence/non-convergence, cross-cadence effects, delayed-effect checkpoint, conservation, crash-before-commit and resume equivalence.

**Acceptance:**

- allowed topological permutations produce the same committed hash;
- an undeclared dependency/read/write causes zero state writes;
- cycles are either declared feedback groups or rejected;
- non-convergence and validation failure leave the prior checkpoint current;
- delayed processes survive checkpoint/restart with identical due effects;
- monthly legacy federates coexist with event-driven/multi-rate V3 components through timestamped effects;
- no EHS or Canon gate appears in scheduler admission;
- the `round2/wp10-populations-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/causal-scheduler.json` and deterministic schedule traces.

**Commit:** `feat(runtime): implement causal scheduler processes and transactions`  
**Tag:** `round2/wp11-causal-runtime-complete`  
**Rollback:** select `round2/wp10-populations-complete`; no staged transaction may survive a failed commit.

### WP12 — Uncertainty and branch identities

**Objective:** Complete DEC-ARCH-011 after the world and causal-runtime chain through DEC-ARCH-010 is accepted.

**Architecture:** DEC-ARCH-001, 002, 011, 015, 016; true dependencies include `WP04–WP11 / DEC-ARCH-003–010`.

**Implement:**

- aleatory, epistemic, model-form, measurement, structural and semantic uncertainty carriers, dependence and propagation;
- explicit path-dependence carriers for commitments, irreversible investments, precedent, routines, learning, network effects, trauma/collective memory, technology and demography, each with persistence/decay/reinforcement/disruption rules;
- branch manifests for Actual, ensemble, counterfactual, benchmark, sensitivity and intervention lanes;
- parent checkpoint, fork time, intervention, permitted claims and authority binding;
- semantic RNG addressing independent of roster order.

**Tests:** branch collision/isolation, Actual rerun nonreplacement, RNG stability under roster growth, uncertainty propagation and path-carrier persistence/decay/disruption across checkpoint and resolution transitions.

**Acceptance:**

- an Actual is never relabeled as most probable merely because it is Actual;
- raw ensemble frequency is never exposed as calibrated historical probability without a calibration record;
- an intervention/fork always receives a new branch identity;
- adding an unrelated entity does not perturb existing random addresses;
- the `round2/wp11-causal-runtime-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/uncertainty-branches.json`.

**Commit:** `feat(runtime): implement uncertainty and branch identities`  
**Tag:** `round2/wp12-uncertainty-branches-complete`  
**Rollback:** select `round2/wp11-causal-runtime-complete`; branch artifacts are immutable and never merged by rollback.

### WP13 — Trace, source, observation and evidence boundary

**Objective:** Complete DEC-ARCH-012 after DEC-ARCH-011, preserving the world-truth-to-historiography separation and all approved clocks.

**Architecture:** DEC-ARCH-001, 002, 006, 011, 012, 015, 016; true dependency `WP12 / DEC-ARCH-011` plus the Resolution's 002/003/006–011 chain.

**Implement:**

- world trace generation and historically situated source production, survival, suppression and destruction;
- archive/access events and observer-specific access policy;
- observations with observer, source, access event, information cutoff and uncertainty;
- evidence-admission records separate from observation and claims;
- the approved distinct occurrence, actor-knowledge, record-creation/revision, archive/access, EHS-acquisition, interpretation/review, publication and system-transaction/supersession clocks, plus separately typed source/observation/Canon/qualification/frontier timestamps;
- EHS observation-reader port with no truth-store capability.

**Tests:** inaccessible-source behavior, suppression/silence, source/observation/evidence chain, no-future-leakage, eight-clock non-conflation and truth-store capability denial.

**Acceptance:**

- every evidence object resolves to an observation, source/access chain or an explicitly identified external source;
- EHS code cannot import or receive a world-truth repository object;
- refreshing a perception record does not refresh inaccessible foreign knowledge;
- no `current_month` or other aggregate field replaces any approved clock;
- the `round2/wp12-uncertainty-branches-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/trace-source-observation-evidence.json`.

**Commit:** `feat(runtime): implement source observation evidence boundary`  
**Tag:** `round2/wp13-observation-boundary-complete`  
**Rollback:** select `round2/wp12-uncertainty-branches-complete`; source, observation and evidence records remain immutable.

### WP14 — Complete EHS V3 and governed AI Agent workflows

**Objective:** Implement EHS as an operational, highly automated but governed historical cognition and historiography system.

**Architecture:** DEC-ARCH-001, 011–017; true dependencies `WP12–WP13 / DEC-ARCH-011–012` for DEC-ARCH-013.

**Implement:**

- research-question objects binding object, lane, scope, horizon, information cutoff, evidence standard, comparison/falsification and claim language;
- source/evidence admission, support/opposition, claims, hypotheses, causal explanations and counterfactual comparisons;
- exploratory, official nonpublic and official/public claim profiles with evidence, uncertainty-language, downgrade and abstention rules;
- content-bound citations and immutable submitted claim/product versions;
- dependency graph with automatic stale/suspend propagation when evidence, model, category, qualification or upstream claim changes;
- Agent registry, provider/model/tool identity, prompt/instruction hash, input/output hash, token/tool receipt and execution environment;
- orchestrated researcher, source analyst, causal analyst, counterfactual analyst, red-team reviewer, synthesizer, writer and editor roles;
- structurally independent review: distinct reviewer identity, immutable submission hash, no author mutable session/memory reuse, separation-of-duty check, conflict declaration and independent execution provenance;
- synthesis, revision, supersession and historiographical product workflow;
- harm-review gate and accountable presentation policy;
- default-deny permissions; no EHS adapter to hwsctl/tranchectl and no simulation-admission permission;
- real provider adapter behind `AgentProvider` plus deterministic test provider; credentials remain external and are never stored in Git or receipts.

**Tests:** evidence admission, claim/citation binding, insufficient-evidence abstention, language downgrade, immutable review, reviewer conflict/same-session rejection, model/tool provenance, dependency staleness, revision/supersession, harm review, provider failure recovery and simulation-control denial.

**Acceptance:**

- complete workflow executes research question → admitted evidence → claims/hypotheses/explanation → independent review → synthesis/revision → product candidate;
- every generated object binds exact inputs, model/provider/tool/instruction identities and output hash;
- material official/public claims cannot pass with persona switching as the only reviewer separation;
- a changed source or dependency marks downstream claims/products stale or suspended without rewriting prior versions;
- evidence grade controls claim language and can force abstention;
- EHS unavailable or failed never blocks an otherwise valid simulation progression;
- EHS has no Actual replacement, Canon, reroll, official-run, simulation-veto or publication-grant capability.
- the `round2/wp13-observation-boundary-complete` tag is the recorded predecessor.

**Evidence:** `evidence/conformance/ehs-workflow.json`, reviewer-independence matrix, Agent provenance sample and dependency-propagation graph.

**Commit:** `feat(ehs): implement governed Agent historiography system`  
**Tag:** `round2/wp14-ehs-complete`  
**Rollback:** retain immutable EHS objects; select `round2/wp13-observation-boundary-complete` or supersede a defective derived object through the revision API.

### WP15 — Control plane, present-state reducer and authority-safe commands

**Objective:** Provide one typed, audited control boundary for GUI reads and operator commands without making current configuration an authority source.

**Architecture:** META-ARCH-001; DEC-ARCH-001, 002, 010–013, 015, 017; depends on `WP14` and therefore the full DEC-ARCH-003–013 true-dependency chain.

**Implement:**

- GUI-owned child-process server using length-prefixed UTF-8 JSON over stdio; no listener by default;
- protocol handshake binding schema catalog, process identity, executable hash and supported capabilities;
- generated, versioned method/path routing for the complete local API. `contracts/v3/protocol/route-catalog.json` is normative and MUST contain one entry for every query operation in GUI Specification §12.1 and every command type in GUI Specification §13.3. Query operations map deterministically to `GET /api/v3/query/{service-id}/{operation-id}`; commands map to `POST /api/v3/commands/{command-type}`. The following stable convenience routes are mandatory aliases to the same handlers and authority path:

```text
GET  /api/v3/status
GET  /api/v3/baselines/{id}
GET  /api/v3/authority/{subject-id}
GET  /api/v3/worlds/{world-id}/branches
GET  /api/v3/proposals
GET  /api/v3/checkpoints/{id}
GET  /api/v3/entities/{id}
GET  /api/v3/entities/{id}/lineage
GET  /api/v3/entities/{id}/agency
GET  /api/v3/events
GET  /api/v3/processes
GET  /api/v3/causal-chains/{id}
GET  /api/v3/resolution
GET  /api/v3/coverage
GET  /api/v3/observations
GET  /api/v3/ehs/questions|evidence|claims|reviews|products
GET  /api/v3/qualifications
GET  /api/v3/audit/receipts
POST /api/v3/commands/execution/preflight
POST /api/v3/commands/execution/start
POST /api/v3/commands/execution/cancel-safe-boundary
POST /api/v3/commands/canon-delivery/validate
POST /api/v3/commands/canon-delivery/commit
POST /api/v3/commands/ehs/activities
POST /api/v3/commands/ehs/submissions
POST /api/v3/commands/ehs/reviews
POST /api/v3/commands/governance/import
POST /api/v3/commands/proposals
POST /api/v3/commands/branches/proposals
POST /api/v3/commands/artifacts/export
```

`GET /api/v3/proposals` maps exclusively to `IProposalQueryService.QueryProposals`. `GetProposal` and `GetProposalHistory` use their individually generated normative routes and cannot be selected by collection-alias parameter inference. Contract tests assert the alias and generated routes reach the same corresponding handlers and snapshot/authorization path.

- project-status reducer with the eight approved occurrence/world-valid, actor-knowledge, record-creation/revision, archive/access, EHS-acquisition, interpretation/review, publication and system-transaction/supersession clocks, plus separately typed execution, Canon, EHS/research, tranche-review, qualification-by-profile, publication/product and displayed Control Center/control-plane frontiers/statuses;
- typed world/entity/timeline/branch/proposal/EHS/governance/qualification/provenance queries;
- default-deny command envelope with command/request identity, idempotency key, requested action, exact subject/lane/branch/checkpoint, principal/session/permission context, authority and qualification refs, expected snapshot/revision, canonical parameters hash, dry-run/write-plan hash, bound confirmation token, nonce/deadline, signature and correlation ID;
- resolved-path write boundary and trust-store/signature verification;
- read-only hwsctl/tranchectl/status adapters and narrowly authorized command gateways;
- `commands/tranche_admission.py`, a successor-tranche admission evaluator whose accepted inputs are exact execution authority, controller/runtime/qualification profile, branch, run profile and input-checkpoint bindings; its admission contract has no EHS, Source Ecology, EHRP, research-readiness or publication prerequisite;
- a legacy tranche evidence projection in `adapters/tranchectl.py` that verifies and exposes the standing-delegation, workflow-decision, addendum, continuation-qualification, parent-authority, terminal-state and `tranchectl.py` hashes without executing, modifying or reinterpreting the historical controller; successor admission never calls legacy `tranchectl.py`;
- a doctor command that hashes every baseline-bound controller, runtime, source, configuration and environment artifact, compares it with the exact qualification subject, and reports source drift plus installer/import origin rather than operational health alone;
- exact Canon delivery binding to signed decision, branch, run, input checkpoint and output checkpoint hashes;
- EHS gateway with no HWS control route;
- one proposal-only gateway implementing the six exact GUI proposal command types. It validates the sealed `ProposalEnvelope`, dispatches `RESOLUTION_CHANGE`, `ENTITY_CHANGE` and `BRANCH_INTERVENTION` only to `PROPOSAL_RESOLUTION_STORE`, `PROPOSAL_ENTITY_STORE` and `PROPOSAL_BRANCH_STORE` respectively, appends immutable revisions, and has no runtime/world/entity/resolution/branch creation capability;
- append-only command receipt and failure audit.

**Tests:** protocol framing/routing/handshake, route-catalog completeness against every GUI §12.1/§13.3 operation, proposal schema/kind/handler/store isolation and zero-runtime-mutation behavior, stable error-code mapping, stale request, idempotency/confirmation binding, process crash/restart, permission matrix, boundary escape, trust-root mutation, doctor source-drift detection, hwsctl/EHS separation, independent status clocks, Canon exact binding and zero-write rejection. `tests/python/unit/control/test_successor_tranche_admission_excludes_ehs.py` must prove that an otherwise identical valid successor admission is unchanged when EHS and Source Ecology are absent, unavailable, stale or hash-different; that neither can grant admission; that missing/invalid execution authority, runtime, qualification, branch or checkpoint bindings still deny admission; and that the legacy authority/controller evidence hashes remain exact. A separate qualification-gate test MUST prove that failed, suspended, expired or missing Historical World, Causal Model, EHS or Historiographical Product qualification cannot veto otherwise-valid simulation progression; only the exact required Simulation Qualification scope and independent execution admission inputs may deny that progression.

**Acceptance:**

- `MainViewModel`-style EHS prerequisite is not reproduced: EHS status never determines `CanRun`;
- successor tranche admission excludes EHS and Source Ecology from both grant and veto inputs while preserving their historical appearance in the immutable March-August authority evidence; the legacy `HWS/tools/tranchectl/tranchectl.py` remains byte-identical at `3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253` and is not invoked for successor admission;
- every successor admission decision binds the exact execution authority, runtime/controller qualification, branch, run profile and input checkpoint and emits an auditable allow/deny receipt; historical tranche evidence is never treated as reusable authority;
- month/file naming cannot produce Canon status;
- a Canon package with changed trust root, authority, qualification, latch, run root or checkpoint hash is rejected with zero writes;
- every state-changing command returns a durable receipt or a zero-write failure;
- GUI cannot bypass the control process and cannot execute hwsctl/tranchectl directly;
- doctor reports the current 41-file-qualified versus 40-file-live controller mismatch as drift and does not call either subject a qualified successor;
- every GUI query and command resolves through the normative route catalog; an unmapped GUI operation or orphan route fails contract acceptance;
- every proposal command has one exact schema variant, handler and logical store; cross-kind payloads or predecessor/base-snapshot mismatches fail with zero writes, and accepted proposals create no runtime/entity/resolution/branch/realization state;
- non-execution qualification-profile failure affects only the profile's claims/use and never blocks otherwise-valid simulation progression;
- malformed/oversized protocol frames are rejected without command execution;
- reads continue in explicitly degraded mode if one nonessential component is unavailable.

**Evidence:** `evidence/conformance/control-plane-authority.json`, `evidence/conformance/successor-tranche-admission.json`, legacy-tranche hash projection, command permission matrix and rejection receipts.

**Commit:** `feat(control): implement authority-safe control plane`  
**Tag:** `round2/wp15-control-plane-complete`  
**Rollback:** stop/select `round2/wp14-ehs-complete` or the prior control-plane binary identity; command receipts remain immutable.

### WP16 — Complete Control Center GUI and installable candidate

**Objective:** Make ELBA WORLD observable, operable and intelligible through the required operator interface.

**Architecture:** GUI implications of META-ARCH-001 and DEC-ARCH-001–017; depends on `WP15` control-plane acceptance.

**Implement:**

- WPF shell/navigation and all twelve views named in section 3;
- permanent lane ribbon distinguishing Actual, Canon, EHS/research, ensemble, counterfactual, benchmark, diagnostic and intervention contexts;
- Overview: architecture/baseline/runtime/world identities, independent frontiers, tranche, qualification and provenance status;
- Operations: permitted diagnostic/test/official actions, preflight, dry-run plan, authority evidence, confirmation and receipt;
- World Explorer: global map/list, coverage class, regional/domain resolution and boundary residuals;
- Entity Explorer: identity, facets, lifecycle, lineage, membership, containment, agency and permitted perception history;
- Timeline/Causality: events, persistent processes, causal dependencies, delays, feedback and branch identity;
- Branch/Uncertainty: parentage, lane, interventions, uncertainty carriers and claim restrictions;
- Sources/Observations and Research/Claims: source/access/evidence chains, claims, hypotheses and explanations;
- Review/Products: immutable submission, reviewer independence, review status, synthesis, revision and product provenance;
- Governance/Qualification and Provenance/Integrity: exact authority, supersession, qualification scopes, hashes, staleness and permitted claims;
- Diagnostics/Settings: component availability, schema handshake, local paths, provider configuration status and non-secret diagnostics;
- accessible keyboard navigation, scalable layouts, deterministic loading/error/empty/stale/degraded states;
- generated DTOs and typed services only; no ad hoc filesystem parsing in view models.
- the Windows installer project under `packaging/windows/`, producing an installable, signed/hash-bound candidate without selecting or activating it.

**Tests:** all .NET tests, generated-contract round trips, view-model state matrices, fake control process integration, EHS-unavailable behavior, exact Canon binding, command confirmation, lane styling/labels, keyboard navigation and basic accessibility automation.

**Acceptance:**

- every required screen is functional and backed by a real query/command path, not placeholder text;
- Actual/Canon/EHS and analytical lanes are never represented by one shared current date or undifferentiated color/status;
- every displayed PASS/CURRENT/CANON value exposes its subject, source and authority details;
- unavailable, unknown, stale, unauthorized and not-applicable are visually and semantically distinct;
- command controls are enabled only by control-plane permission decisions and always show the target lane;
- GUI remains usable for read-only inspection when EHS or a provider is unavailable;
- build produces an installable side-by-side V3 package and signed/hash-bound candidate manifest;
- install, uninstall and rollback are rehearsed only against an isolated image under `runtime/scratch/install-rehearsal/`; the rehearsal does not write a production product directory, overwrite `HWSControlCenter.exe`, or switch any application pointer;
- production installation, application-pointer switch and activation remain prohibited unless gate `A0_ACTIVATION_AUTHORIZED` is separately satisfied for the exact candidate.

**Evidence:** `evidence/builds/control-center-build.json`, isolated install/uninstall/rollback rehearsal receipt, UI test summary, screenshots for all principal views and GUI protocol conformance.

**Commit:** `feat(gui): implement complete V3 Control Center`  
**Tag:** `round2/wp16-control-center-complete`  
**Rollback:** discard the isolated staged install image and select `round2/wp15-control-plane-complete`; existing v1.2.0 and prior executables remain untouched.

### WP17 — Full migration rehearsal and end-to-end integration

**Objective:** Demonstrate the integrated approved architecture on disposable/nonofficial subjects without changing Actual or Canon.

**Architecture:** META-ARCH-001; DEC-ARCH-001–017 collectively; depends on `WP16` and the complete ordered implementation chain.

**Implement and execute:**

1. Verify/import exact legacy inputs.
2. Migrate the August checkpoint into a derived V3 nonofficial continuation candidate.
3. Load global causal-presence resources and validate all domain boundaries.
4. Run a deterministic nonofficial integration scenario including:
   - at least one entity lifecycle/succession transition;
   - an evolving agency decision based on permitted observations/memory;
   - a delayed cross-domain process;
   - resolution promotion and demotion;
   - an external low-resolution causal influence;
   - an uncertainty-bearing branch and a distinct counterfactual/intervention;
   - world trace/source generation and observer access;
   - EHS evidence admission, claim, explanation, independent review, revision and product candidate;
   - Control Center inspection of all lanes and an audited diagnostic command.
5. Resume from an intermediate checkpoint and compare final content hashes.

**Tests:** all integration, migration, reproducibility and GUI protocol suites.

**Acceptance:**

- workflow passes without writing any protected root;
- migration and all outputs carry nonofficial branch/baseline identities;
- repeated execution on the same qualified candidate environment is hash-identical where deterministic identity promises bitwise equality;
- checkpoint/resume equals uninterrupted execution;
- EHS reads only observations/evidence;
- Control Center displays exact independent frontiers and the nonofficial lane;
- no old Actual, Canon, EHS, run, tranche or GUI artifact changes hash or mtime;
- all failures produce bounded rollback and auditable evidence.

**Evidence:** `evidence/tests/nonofficial-e2e-summary.json`, full identity graph, final checkpoint/trace hashes, EHS product-candidate hash and protected-root before/after manifest.

**Commit:** `test(integration): accept complete V3 nonofficial workflow`  
**Tag:** `round2/wp17-integration-accepted`  
**Rollback:** derived integration branch/store may be removed or archived; protected legacy subjects remain the operational rollback source.

### WP18 — Architecture conformance, long-horizon verification and qualification candidates

**Objective:** Produce evidence for every approved architecture record and every non-transitive qualification profile.

**Architecture:** META-ARCH-001; DEC-ARCH-001–017, especially DEC-ARCH-015 and 017; depends on `WP17`.

**Implement and execute:**

- architecture conformance runner mapping every requirement to implementation, test and evidence;
- explicit 10-year, 50-year and 100+-year synthetic/derived tests for entity ecology, process persistence, resolution, semantic change, archives and migrations;
- deterministic/reproducibility and platform-boundary tests;
- profile-specific qualification candidates for the five approved primary families:
  - Simulation Qualification, with runtime, scheduler/composition-implementation and Control Plane/GUI live-conformance scopes;
  - Historical World Qualification, with global coverage, dynamic resolution, entity lifecycle/lineage, semantic continuity, long-horizon and harm-preservation scopes;
  - Causal Model Qualification, with cross-model composition, boundary closure, uncertainty/sensitivity, resolution-sensitive validity and branch-comparability scopes;
  - EHS Qualification, with evidence integrity, Agent/model/tool assurance and structural-independent-review scopes;
  - Historiographical Product Qualification, with exact claim/product, citation, independent/harm review, revision and publication-separation scopes;
- preserve every named scope/subprofile as exact and non-transitive without inventing an overall ELBA PASS or an additional primary family;
- each envelope binds exact subject/dependency hashes, scope/use, criteria, evidence, assessor identity/independence, assumptions/UQ, permitted/forbidden claims, validity, failure, revoke, supersession and requalification conditions.

**Acceptance:**

- all tests pass from a clean clone/checkpoint of the implementation repository;
- no architecture requirement is marked by TODO, placeholder, skipped mandatory test or undefined future enhancement;
- every DEC maps to at least one executable conformance test and evidence object;
- all required qualification profiles and named subprofiles remain separate and non-transitive;
- ROM/stress/determinism evidence is not relabeled as historical trajectory truth or calibrated probability;
- material change and dependency change invalidate only the correctly scoped qualification candidates;
- failure, suspension, expiry or absence of a non-execution qualification profile limits only its named claims/use and cannot block otherwise-valid simulation progression;
- long-horizon archive/checkpoint objects remain readable or migrate with explicit information-loss debt.

**Evidence:** `evidence/conformance/architecture-conformance-index.json`, `evidence/reproducibility/`, `evidence/qualification-candidates/` and a complete `EVIDENCE_INDEX.json`.

**Commit:** `test(conformance): complete architecture and qualification evidence`  
**Tag:** `round2/wp18-conformance-complete`  
**Rollback:** qualification candidates are superseded by new candidate identities; never alter a prior candidate record.

### WP19 — Release candidate, rollback package and activation handoff

**Objective:** Freeze a complete V3 implementation candidate and provide all artifacts needed for a separately governed activation.

**Architecture:** META-ARCH-001; DEC-ARCH-002, 015, 017; all GUI/operator-safety implications; depends on `WP18`.

**Implement:**

- clean-build automation and software bill of materials;
- source, wheel/package and Control Center candidate manifests;
- exact schema/model/config/environment/dependency identities;
- migration package and dry-run receipt;
- side-by-side install/uninstall/rollback procedure and isolated-staging rehearsal;
- limitations, permitted/prohibited claims and ungranted authority list;
- final evidence index and release-candidate content root;
- activation checklist separated into implementation-complete, qualification-granted and activation-authorized sections.

**Acceptance:**

- a clean workspace clone builds, tests and reproduces the candidate manifests;
- release verification detects any one-byte source, contract, model, configuration, dependency or GUI package change;
- the installable candidate is installed, uninstalled and rolled back only in isolated `runtime/scratch/install-rehearsal/`, proving side-by-side layout without touching or selecting a production runtime;
- production install, pointer switch or activation is performed only if `A0_ACTIVATION_AUTHORIZED` is separately granted for the exact candidate; absent A0, the handoff stops with an installable candidate and rehearsal evidence;
- no candidate artifact claims qualification, Canon, Actual replacement, official execution or publication unless an exact external authority artifact grants it;
- the complete approved architecture is implemented; remaining items, if any, are named activation authorities rather than deferred engineering features.

**Evidence:** `evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json`, SBOM, clean-build receipt, isolated install/uninstall/rollback rehearsal and activation-gate matrix.

**Commit:** `chore(release): freeze complete V3 implementation candidate`  
**Tag:** `round2/v3-complete-implementation-candidate`  
**Rollback:** discard only the isolated staged install image and retain release/migration/rehearsal evidence; the prior operational system remains selected because production install/pointer activation did not occur without A0.

## 7. Commit and rollback ledger

| Sequence | Required commit message | Required tag | Rollback base |
|---:|---|---|---|
| 0.0 | `chore: establish isolated round2 workspace` | policy-only commit `5d7f214aa81713e034127ea7a1b3341b447ce4fe` | immutable preimplementation rollback point |
| 0.1 | `chore: harden round2 protected roots` | policy-only commit `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8` | `5d7f214aa81713e034127ea7a1b3341b447ce4fe` |
| 1 | `chore(round2): establish verified imports and build skeleton` | `round2/wp00-imports-complete` | `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8` |
| 2 | `feat(contracts): implement complete V3 contract catalog` | `round2/wp01-contracts-complete` | WP00 tag |
| 3 | `feat(platform): add identity authority provenance and durable stores` | `round2/wp02-platform-foundation-complete` | WP01 tag |
| 4 | `feat(migration): add hash-bound legacy adapters and migration preflight` | `round2/wp03-legacy-preflight-complete` | WP02 tag |
| 5 | `feat(world): implement minimum historical world foundation` | `round2/wp04-minimum-world-complete` | WP03 tag |
| 6 | `feat(world): implement global causal presence boundaries` | `round2/wp05-global-presence-complete` | WP04 tag |
| 7 | `feat(world): implement dynamic multi resolution` | `round2/wp06-dynamic-resolution-complete` | WP05 tag |
| 8 | `feat(world): implement evolving historical agency` | `round2/wp07-agency-complete` | WP06 tag |
| 9 | `feat(world): implement entity lifecycle and lineage` | `round2/wp08-lifecycle-complete` | WP07 tag |
| 10 | `feat(world): implement political order facets and continuity` | `round2/wp09-political-order-complete` | WP08 tag |
| 11 | `feat(world): implement populations identities and migration networks` | `round2/wp10-populations-complete` | WP09 tag |
| 12 | `feat(runtime): implement causal scheduler processes and transactions` | `round2/wp11-causal-runtime-complete` | WP10 tag |
| 13 | `feat(runtime): implement uncertainty and branch identities` | `round2/wp12-uncertainty-branches-complete` | WP11 tag |
| 14 | `feat(runtime): implement source observation evidence boundary` | `round2/wp13-observation-boundary-complete` | WP12 tag |
| 15 | `feat(ehs): implement governed Agent historiography system` | `round2/wp14-ehs-complete` | WP13 tag |
| 16 | `feat(control): implement authority-safe control plane` | `round2/wp15-control-plane-complete` | WP14 tag |
| 17 | `feat(gui): implement complete V3 Control Center` | `round2/wp16-control-center-complete` | WP15 tag |
| 18 | `test(integration): accept complete V3 nonofficial workflow` | `round2/wp17-integration-accepted` | WP16 tag |
| 19 | `test(conformance): complete architecture and qualification evidence` | `round2/wp18-conformance-complete` | WP17 tag |
| 20 | `chore(release): freeze complete V3 implementation candidate` | `round2/v3-complete-implementation-candidate` | WP18 tag |

At each boundary, record `HEAD`, tree hash, schema-catalog hash, dependency lock hash, test-summary hash and evidence-index hash. If work within a package needs multiple commits, the listed message is the final package acceptance commit; intermediate commits must remain narrowly scoped.

## 8. Required build and verification commands

Round 2 may choose platform-equivalent invocations, but must provide these stable entry points in `pyproject.toml` or `tools`:

```powershell
# All temporary files and package-manager state remain inside ignored workspace scratch.
$round2Scratch = Join-Path (Get-Location) 'runtime\scratch'
$env:TEMP = Join-Path $round2Scratch 'temp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path $round2Scratch 'pip-cache'
$env:UV_CACHE_DIR = Join-Path $round2Scratch 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $round2Scratch 'uv-python'
$env:NUGET_PACKAGES = Join-Path $round2Scratch 'nuget-packages'
$env:NUGET_HTTP_CACHE_PATH = Join-Path $round2Scratch 'nuget-http-cache'
$env:NUGET_PLUGINS_CACHE_PATH = Join-Path $round2Scratch 'nuget-plugins-cache'
$env:DOTNET_CLI_HOME = Join-Path $round2Scratch 'dotnet-cli-home'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
New-Item -ItemType Directory -Force -Path $env:TEMP, $env:PIP_CACHE_DIR, $env:UV_CACHE_DIR, $env:UV_PYTHON_INSTALL_DIR, $env:NUGET_PACKAGES, $env:NUGET_HTTP_CACHE_PATH, $env:NUGET_PLUGINS_CACHE_PATH, $env:DOTNET_CLI_HOME | Out-Null

# Locked environments: inside the isolated workspace only
uv lock --check
uv sync --frozen --all-extras
.\.venv\Scripts\python.exe tools\verify_dependency_locks.py

# Contract generation and validation
.\.venv\Scripts\python.exe tools\generate_schema_models.py --check
.\.venv\Scripts\python.exe -m pytest tests\python\contract

# Component and migration tests
.\.venv\Scripts\python.exe -m pytest tests\python\unit
.\.venv\Scripts\python.exe -m pytest tests\python\migration

# .NET GUI
dotnet restore src\dotnet\ElbaWorld.ControlCenter\ElbaWorld.ControlCenter.sln --locked-mode
dotnet build src\dotnet\ElbaWorld.ControlCenter\ElbaWorld.ControlCenter.sln --configuration Release --no-restore
dotnet test src\dotnet\ElbaWorld.ControlCenter\ElbaWorld.ControlCenter.sln --configuration Release --no-build

# Installer candidate and install/uninstall/rollback rehearsal: ignored isolated staging only
powershell -NoProfile -File packaging\windows\build_installer.ps1 -OutputRoot runtime\scratch\install-rehearsal\candidate
powershell -NoProfile -File packaging\windows\verify_installer.ps1 -InstallerRoot runtime\scratch\install-rehearsal\candidate -RehearsalRoot runtime\scratch\install-rehearsal\image

# Nonofficial migration and integration only
.\.venv\Scripts\python.exe tools\rehearse_migration.py --plan migrations\plans\europe1890-hws35-to-world-v3.json --output runtime\scratch\migration-rehearsal
.\.venv\Scripts\python.exe tools\run_nonofficial_e2e.py --output runtime\scratch\e2e

# Complete verification/evidence
.\.venv\Scripts\python.exe -m pytest tests\python
.\.venv\Scripts\python.exe tools\architecture_conformance.py --output evidence\conformance
.\.venv\Scripts\python.exe tools\generate_evidence_index.py --check
.\.venv\Scripts\python.exe tools\verify_release_candidate.py
```

The migration and E2E tools must refuse `--official`, an existing official run root, or any output outside the isolated workspace unless a later implementation deliberately adds a separately authorized official gateway. Test commands must snapshot protected input metadata before and after and fail if any protected input changes.

## 9. Architecture-to-work-package acceptance matrix

| Architecture record | Primary implementation | Mandatory acceptance evidence |
|---|---|---|
| META-ARCH-001 | WP00–WP03, WP15, WP18–WP19 | Integrated identity/authority graph; exact subjects; independent versions; supersession and trust tests |
| DEC-ARCH-001 | WP01, WP13–WP15 | Research charter/claim-policy fixtures and EHS workflow evidence |
| DEC-ARCH-002 | WP02–WP03, WP12–WP13, WP15, WP17 | Frontier inheritance/loss ledger; independent clocks; no future leakage; no EHS progression veto |
| DEC-ARCH-003 | WP04 | Typed world state and minimum-worldhood conformance; acceptance predecessor for WP05 |
| DEC-ARCH-004 | WP05 | Domain coverage manifests, explicit boundaries/residuals and no-silent-zero tests; predecessor tag binds WP04 |
| DEC-ARCH-005 | WP06 | Resolution-vector, evidence-ceiling, hysteresis, promotion/demotion and loss tests; predecessor tag binds WP05 |
| DEC-ARCH-006 | WP07, WP13 | Agency episodes, perception/memory/decision trace and truth-access denial; predecessor tag binds WP06 |
| DEC-ARCH-007 | WP08 | Lifecycle, lineage and allocation atomicity tests; predecessor tag binds WP07 |
| DEC-ARCH-008 | WP03, WP09 | Separate political-order facets and succession/recognition tests; predecessor tag binds WP08 |
| DEC-ARCH-009 | WP10 | Population/community/identity/language and migration-network tests; predecessor tag binds WP09 |
| DEC-ARCH-010 | WP11 | Read/write, partial order, transaction, feedback, process and replay evidence; predecessor tag binds WP10 |
| DEC-ARCH-011 | WP12 | Typed uncertainty, lane/branch identity and semantic RNG tests; predecessor tag binds WP11 |
| DEC-ARCH-012 | WP13 | Truth/trace/source/observation/evidence/claim separation and eight-clock tests; predecessor tag binds WP12 |
| DEC-ARCH-013 | WP14–WP16 | Complete EHS Agent workflow, independent review, permission denial and GUI views; predecessor tag binds WP13 |
| DEC-ARCH-014 | WP04, WP07–WP10, WP14 | Time-valid contested semantic assertions/mappings and compatibility history |
| DEC-ARCH-015 | WP02–WP14, WP17–WP19 | Century tests, archive/readability, migration/loss and dependency-staleness evidence |
| DEC-ARCH-016 | WP04, WP07–WP10, WP14, WP16 | Typed harm process, contested responsibility, silence, accountable review and non-gamified UI |
| DEC-ARCH-017 | WP02, WP15, WP18–WP19 | Exact non-transitive qualification candidates and invalidation/requalification graph |

## 10. Final Round-2 definition of done

Round 2 is complete only when all of the following are true:

1. All repository paths and executable contracts in this blueprint exist and are implemented; no approved capability is represented only by a stub, mock in production wiring, TODO, disabled test or future-work note.
2. Sealed HWS 3.5, legacy state, Actual, Canon, EHS v1, Governance, official runs/tranches and existing GUI products remain unchanged and hash-verifiable.
3. HWS 3.5 operates as a hash-bound legacy kernel under strict V3 projections; V3 does not claim that the sealed core itself was modified or globally qualified.
4. Global world state, explicit causal boundaries, all required domain networks and dynamic multi-resolution are operational.
5. Dynamic entity lifecycle/lineage, political-order facets, populations/identities and evolving agency are operational and integrated into scheduling.
6. Declared causal composition, multi-cadence time, staged commit, feedback, delayed processes, checkpoint/replay and invalid-execution rollback are operational.
7. Uncertainty and Actual/ensemble/counterfactual/benchmark/sensitivity/intervention identities are non-confusable and reproducible.
8. World truth, actor knowledge, traces, sources, observations, evidence, claims, Canon and EHS products are technically separated.
9. EHS executes the complete governed Agent historiography workflow with content binding, model/tool provenance, default-deny permissions, dependency-aware revision and structural reviewer independence.
10. Simulation admission is independent of EHS, historian, AI, review and Canon status.
11. Harm representation has typed provenance, affected-population and responsibility semantics, accountable review and non-gamified presentation.
12. The Control Center implements all required views, independent lane/status presentation, typed read services, safe commands, degraded/error states and operator-facing provenance.
13. Canon display requires exact decision/branch/run/checkpoint binding; date or filename is never sufficient.
14. Python, contract, migration, integration, reproducibility, long-horizon and .NET/GUI tests pass from a clean checkout of the candidate commit.
15. A complete nonofficial end-to-end run and migration rehearsal pass with protected-root before/after equality.
16. Architecture-conformance evidence covers META-ARCH-001 and every DEC-ARCH-001–017.
17. Qualification candidates bind exact subjects and remain non-transitive; official status is recorded only if separately granted.
18. The V3 package builds as an installable side-by-side candidate, has an exact content/SBOM manifest, and passes install/uninstall/rollback rehearsal only in isolated `runtime/scratch/install-rehearsal/`; production installation, pointer switch and activation remain gated by `A0_ACTIVATION_AUTHORIZED`.
19. `evidence/EVIDENCE_INDEX.json` resolves every acceptance claim to a hash-bound artifact, test or receipt.
20. The final report distinguishes implementation completion, qualification, activation, official execution, Canon and publication authority without collapsing them.
21. The acceptance/tag chain proves `DEC-ARCH-003 -> 004 -> 005 -> 006 -> 007 -> 008 -> 009 -> 010` completed in the exact WP04→WP11 order, with no later decision accepted before its predecessor tag.

Passing unit tests alone is insufficient. Passing a demo scenario alone is insufficient. A GUI shell with placeholder pages is insufficient. A global registry without reciprocal causal interfaces is insufficient. An Agent prompt collection without immutable provenance, permissions and independent review is insufficient.

## 11. End-state handoff

The final Round-2 handoff must report:

- branch, final commit and release-candidate tag;
- schema catalog, source tree, dependency lock, Python packages and GUI package hashes;
- imported legacy subjects and hashes;
- migration candidate identity and protected-root integrity result;
- test/conformance/reproducibility results;
- qualification profiles granted, failed, pending or not authorized, each by exact subject;
- activation/official-run/Canon/publication gates granted or not granted;
- isolated-staging install/uninstall/rollback rehearsal results, installable-candidate instructions, and the separate A0-gated production installation/activation procedure;
- any failed acceptance criterion.

Do not classify the result as complete if an approved engineering capability remains unimplemented. Do not classify an absent external activation authority as an engineering failure when the complete candidate, fail-closed gate and activation package exist.

**Round-2 readiness:** `READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION`  
**Round-1 remediation status:** `NO REMEDIATION`
