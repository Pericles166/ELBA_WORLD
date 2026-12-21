using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Shell;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.ViewModels;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.UnitTests;

public static class CommandWorkflowTests
{
    private static readonly JsonSerializerOptions WireOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
    public static async Task Run(Action<bool, string> assert)
    {
        var facade = new RecordingFacade(hasSigner: true, stale: false);
        var vm = new OperationsViewModel(facade);
        await WaitUntilAsync(() => vm.LoadState == "READY");

        vm.SelectedCommandType = "world_execution.preflight";
        ConfigureIntent(vm);
        assert(vm.SubmitDryRunCommand.CanExecute(null), "content-bound-zero-write-enabled-with-trusted-signer");
        await vm.SubmitDryRunAsync(CancellationToken.None);
        assert(facade.Submitted.Count == 1 && facade.Submitted[0].DryRun, "zero-write-ui-invokes-real-submit-path");
        assert(!vm.HasPendingConfirmation, "zero-write-does-not-open-mutation-confirmation");
        assert(vm.LastCommandReceipt.Contains("audit=", StringComparison.Ordinal), "command-receipt-visible");

        vm.SelectedCommandType = "world_execution.start";
        ConfigureIntent(vm);
        await vm.SubmitDryRunAsync(CancellationToken.None);
        assert(facade.Submitted.Count == 2 && facade.Submitted[1].DryRun, "mutation-first-submits-dry-run");
        assert(vm.HasPendingConfirmation && vm.PendingWritePlanHash == RecordingFacade.PlanHash, "server-write-plan-exposed-before-commit");
        assert(facade.Submitted[1].WritePlanHash is null && facade.Submitted[1].ConfirmationToken is null,
            "dry-run-envelope-cannot-carry-broker-plan-or-confirmation");
        assert(!vm.ConfirmCommitCommand.CanExecute(null), "mutation-commit-requires-explicit-acknowledgement");
        vm.ConfirmationAcknowledged = true;
        assert(vm.ConfirmCommitCommand.CanExecute(null), "exact-confirmation-enables-fresh-signed-commit");
        await vm.ConfirmAndCommitAsync(CancellationToken.None);
        assert(facade.Submitted.Count == 3 && !facade.Submitted[2].DryRun, "confirmed-mutation-invokes-real-submit-path");
        assert(facade.Submitted[2].WritePlanHash == RecordingFacade.PlanHash && !string.IsNullOrWhiteSpace(facade.Submitted[2].ConfirmationToken), "commit-bound-to-exact-write-plan-and-token");
        assert(facade.Submitted[2].InputRefs.Count == 2 && facade.Submitted[2].InputRefs.Count(item => item == RecordingFacade.ValidationReceipt) == 1,
            "commit-appends-exact-validation-receipt-once");
        assert(!vm.HasPendingConfirmation && !vm.ConfirmationAcknowledged, "confirmation-single-use-after-submit");

        await VerifyCanonSuccessorWorkflowAsync(assert);
        await VerifyAuthoritativePlanFailuresAsync(assert);
        await VerifyCommitReceiptAndEnvelopeFailuresAsync(assert);

        var noSigner = new OperationsViewModel(new RecordingFacade(hasSigner: false, stale: false));
        await WaitUntilAsync(() => noSigner.LoadState == "READY");
        ConfigureIntent(noSigner);
        assert(!noSigner.SubmitDryRunCommand.CanExecute(null), "missing-signing-context-fails-closed");

        var stale = new OperationsViewModel(new RecordingFacade(hasSigner: true, stale: true));
        await WaitUntilAsync(() => stale.LoadState == "STALE");
        ConfigureIntent(stale);
        assert(!stale.SubmitDryRunCommand.CanExecute(null), "stale-snapshot-fails-closed");

        var alteredIntentFacade = new RecordingFacade(hasSigner: true, stale: false, mutateIntent: true);
        var alteredIntent = new OperationsViewModel(alteredIntentFacade);
        await WaitUntilAsync(() => alteredIntent.LoadState == "READY");
        ConfigureIntent(alteredIntent);
        await alteredIntent.SubmitDryRunAsync(CancellationToken.None);
        assert(alteredIntentFacade.Submitted.Count == 0 && alteredIntent.LastCommandResult.Contains("PREPARED_COMMAND_BINDING_INVALID", StringComparison.Ordinal),
            "broker-material-intent-mutation-fails-before-submit");

        var alteredLaneFacade = new RecordingFacade(true, false, FaultMode.PreparedTargetLaneChanged);
        var alteredLane = new OperationsViewModel(alteredLaneFacade);
        await WaitUntilAsync(() => alteredLane.LoadState == "READY");
        alteredLane.SelectedCommandType = "world_execution.start";
        ConfigureIntent(alteredLane);
        await alteredLane.SubmitDryRunAsync(CancellationToken.None);
        assert(alteredLaneFacade.Submitted.Count == 0
            && alteredLane.LastCommandResult.Contains("PREPARED_COMMAND_BINDING_INVALID", StringComparison.Ordinal),
            "signer-or-broker-target-lane-mutation-fails-before-submit");

        var changing = new RecordingFacade(hasSigner: false, stale: false);
        await using var shell = new ShellViewModel(changing);
        assert(shell.ConnectionState == "CONNECTING", "shell-shows-initial-connecting-state");
        changing.ChangeConnection("CONNECTED");
        assert(shell.ConnectionState == "CONNECTED", "shell-observes-connected-transition");
        changing.ChangeConnection("DEGRADED");
        assert(shell.ConnectionState == "DEGRADED", "shell-observes-degraded-transition");
    }

    private static async Task VerifyCanonSuccessorWorkflowAsync(Action<bool, string> assert)
    {
        var facade = new RecordingFacade(hasSigner: true, stale: false);
        var vm = new OperationsViewModel(facade);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        vm.SelectedCommandType = "canon_delivery.validate";
        ConfigureCanonIntent(vm);
        await vm.SubmitDryRunAsync(CancellationToken.None);
        assert(vm.HasPendingConfirmation && vm.PendingCommandType == "canon_delivery.commit",
            "canon-validation-opens-content-bound-successor-commit");
        vm.ConfirmationAcknowledged = true;
        await vm.ConfirmAndCommitAsync(CancellationToken.None);
        CommandPreparationRequest validate = facade.PreparedRequests.Single(item => item.CommandType == "canon_delivery.validate");
        CommandPreparationRequest commit = facade.PreparedRequests.Single(item => item.CommandType == "canon_delivery.commit");
        string[] fields = commit.Parameters.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal).ToArray();
        assert(fields.SequenceEqual(new[] { "authority_envelope", "expected_package_sha256", "package" }),
            "canon-commit-repeats-only-exact-caller-material");
        assert(!commit.Parameters.TryGetProperty("validation", out _), "canon-commit-never-trusts-caller-validation-object");
        assert(CanonicalJson.Sha256(validate.Parameters) == CanonicalJson.Sha256(commit.Parameters),
            "canon-validate-and-commit-caller-material-identical");
        assert(facade.Submitted.Last().InputRefs.Last() == RecordingFacade.ValidationReceipt,
            "canon-commit-inputs-contain-exact-gateway-validation-receipt");
    }

    private static async Task VerifyAuthoritativePlanFailuresAsync(Action<bool, string> assert)
    {
        var tampered = new RecordingFacade(true, false, FaultMode.DryRunPlanHashMismatch);
        var vm = new OperationsViewModel(tampered);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        vm.SelectedCommandType = "world_execution.start";
        ConfigureIntent(vm);
        await vm.SubmitDryRunAsync(CancellationToken.None);
        assert(!vm.HasPendingConfirmation && vm.LastCommandResult.Contains("AUTHORITATIVE_WRITE_PLAN_HASH_MISMATCH", StringComparison.Ordinal),
            "server-plan-hash-tamper-fails-closed");

        var omitted = new RecordingFacade(true, false, FaultMode.DryRunReceiptOmitted);
        vm = new OperationsViewModel(omitted);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        vm.SelectedCommandType = "world_execution.start";
        ConfigureIntent(vm);
        await vm.SubmitDryRunAsync(CancellationToken.None);
        assert(!vm.HasPendingConfirmation && vm.LastCommandResult.Contains("DURABLE_VALIDATION_RECEIPT_REQUIRED", StringComparison.Ordinal),
            "validation-receipt-omission-fails-closed");

        var staleFacade = new RecordingFacade(true, false);
        vm = new OperationsViewModel(staleFacade);
        await WaitUntilAsync(() => vm.LoadState == "READY");
        vm.SelectedCommandType = "world_execution.start";
        ConfigureIntent(vm);
        await vm.SubmitDryRunAsync(CancellationToken.None);
        staleFacade.SnapshotId = "snapshot-2";
        await vm.RefreshPageAsync(CancellationToken.None);
        assert(!vm.HasPendingConfirmation && !vm.ConfirmCommitCommand.CanExecute(null),
            "snapshot-change-invalidates-stale-plan-and-receipt");
    }

    private static async Task VerifyCommitReceiptAndEnvelopeFailuresAsync(Action<bool, string> assert)
    {
        foreach ((FaultMode fault, string expected, string name) in new[]
        {
            (FaultMode.CommitReceiptSwapped, "COMMIT_VALIDATION_RECEIPT_MISMATCH", "commit-receipt-swap-fails-closed"),
            (FaultMode.CommitPlanChanged, "COMMIT_WRITE_PLAN_DIFFERS_FROM_CONFIRMED_PLAN", "commit-plan-change-fails-closed"),
            (FaultMode.SignedEnvelopeMutated, "SIGNED_COMMIT_ENVELOPE_MUTATED_AFTER_SUBMIT", "signed-commit-envelope-mutation-detected"),
        })
        {
            var facade = new RecordingFacade(true, false, fault);
            var vm = new OperationsViewModel(facade);
            await WaitUntilAsync(() => vm.LoadState == "READY");
            vm.SelectedCommandType = "world_execution.start";
            ConfigureIntent(vm);
            await vm.SubmitDryRunAsync(CancellationToken.None);
            vm.ConfirmationAcknowledged = true;
            await vm.ConfirmAndCommitAsync(CancellationToken.None);
            assert(vm.LastCommandResult.Contains(expected, StringComparison.Ordinal), name);
            assert(!vm.HasPendingConfirmation, $"{name}-confirmation-consumed");
        }
    }

    private static async Task WaitUntilAsync(Func<bool> predicate)
    {
        for (int attempt = 0; attempt < 100 && !predicate(); attempt++) await Task.Delay(10);
        if (!predicate()) throw new TimeoutException("ViewModel did not reach its expected load state.");
    }

    private static void ConfigureIntent(PageViewModelBase vm)
    {
        TypedRef reference = TypedRef.Object("urn:elba:test:intent", "1", new string('a', 64));
        string referenceJson = JsonSerializer.Serialize(reference, WireOptions);
        vm.CommandBranchRefJson = referenceJson;
        vm.CommandRealizationRefJson = referenceJson;
        vm.CommandQualificationRefsJson = $"[{referenceJson}]";
        vm.CommandInputRefsJson = $"[{referenceJson}]";
        vm.CommandExpectedRevision = "7";
        vm.CommandParametersJson = JsonSerializer.Serialize(new { admission = new
        {
            execution_authority_ref = reference, controller_runtime_ref = reference, simulation_qualification_ref = reference,
            branch_ref = reference, run_profile_ref = reference, input_checkpoint_ref = reference,
        } }, WireOptions);
    }

    private static void ConfigureCanonIntent(PageViewModelBase vm)
    {
        TypedRef reference = TypedRef.Object("urn:elba:test:intent", "1", new string('a', 64));
        string referenceJson = JsonSerializer.Serialize(reference, WireOptions);
        vm.CommandBranchRefJson = referenceJson;
        vm.CommandRealizationRefJson = referenceJson;
        vm.CommandQualificationRefsJson = $"[{referenceJson}]";
        vm.CommandInputRefsJson = $"[{referenceJson}]";
        vm.CommandExpectedRevision = "7";
        JsonElement content = JsonSerializer.SerializeToElement(new { object_id = "urn:elba:canon:test", value = 7 }, WireOptions);
        JsonElement package = JsonSerializer.SerializeToElement(new
        {
            members = new[] { new { content, sha256 = CanonicalJson.Sha256(content) } },
        }, WireOptions);
        vm.CommandParametersJson = JsonSerializer.Serialize(new
        {
            package,
            expected_package_sha256 = CanonicalJson.Sha256(package),
            authority_envelope = new { authority_id = "authority:test", decision = "ALLOW" },
        }, WireOptions);
    }

    private enum FaultMode
    {
        None,
        DryRunPlanHashMismatch,
        DryRunReceiptOmitted,
        CommitReceiptSwapped,
        CommitPlanChanged,
        SignedEnvelopeMutated,
        PreparedTargetLaneChanged,
    }

    private sealed class RecordingFacade(bool hasSigner, bool stale, FaultMode fault = FaultMode.None, bool mutateIntent = false) : IControlPlaneFacade
    {
        private static readonly JsonElement Plan = JsonSerializer.SerializeToElement(new
        {
            plan_id = "server-plan-1",
            target = "actual-successor-store",
            rollback_semantics = "atomic-no-partial-publication",
            writes = new[] { "SUCCESSOR_EXECUTION_STORE" },
        }, WireOptions);
        private static readonly JsonElement ChangedPlan = JsonSerializer.SerializeToElement(new
        {
            plan_id = "server-plan-2",
            target = "different-store",
            rollback_semantics = "different-plan",
            writes = new[] { "UNEXPECTED_DESTINATION" },
        }, WireOptions);
        public static string PlanHash { get; } = CanonicalJson.Sha256(Plan);
        public static TypedRef ValidationReceipt { get; } = Receipt('b');
        private static readonly TypedRef Principal = Ref("principal");
        private static readonly TypedRef Subject = Ref("world");
        private static readonly TypedRef Permission = Ref("permission");
        private static readonly TypedRef Provenance = Ref("authority");
        private string _connectionState = "CONNECTING";

        public List<CommandEnvelope> Submitted { get; } = [];
        public List<CommandPreparationRequest> PreparedRequests { get; } = [];
        public string SnapshotId { get; set; } = "snapshot-1";
        public string ConnectionState => _connectionState;
        public bool HasCommandSigningContext => hasSigner;
        public TypedRef? SessionRef => Ref("session");
        public event EventHandler? ConnectionStateChanged;

        public void ChangeConnection(string value)
        {
            _connectionState = value;
            ConnectionStateChanged?.Invoke(this, EventArgs.Empty);
        }

        public Task<PageProjection> QueryPageAsync(string serviceId, string operationId, string snapshotToken, CancellationToken cancellationToken)
        {
            var permissions = new[]
            {
                new PermissionProjection("world_execution.preflight", "ALLOW", "AUTHORIZED", Principal, Subject, Permission, [Provenance]),
                new PermissionProjection("world_execution.start", "ALLOW", "AUTHORIZED", Principal, Subject, Permission, [Provenance]),
                new PermissionProjection("canon_delivery.validate", "ALLOW", "AUTHORIZED", Principal, Subject, Permission, [Provenance]),
                new PermissionProjection("canon_delivery.commit", "ALLOW", "AUTHORIZED", Principal, Subject, Permission, [Provenance]),
            };
            return Task.FromResult(new PageProjection(
                SnapshotId, DateTimeOffset.UnixEpoch, stale ? "STALE" : "READY", stale,
                stale ? ["SNAPSHOT_STALE"] : [], [], [], [], permissions, [], ["fixture"], [Provenance], [], [], "VERIFIED", stale ? "STALE" : "READY"));
        }

        public Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken)
        {
            if (!hasSigner) throw new InvalidOperationException("COMMAND_SIGNING_CONTEXT_REQUIRED");
            PreparedRequests.Add(request);
            var envelope = new CommandEnvelope(
                "00000000-0000-4000-8000-000000000001",
                request.CommandType,
                "00000000-0000-4000-8000-000000000002",
                $"CONTROL_COMMAND::{request.CommandType}",
                request.TargetSubjectRef,
                fault == FaultMode.PreparedTargetLaneChanged ? "CANON" : request.TargetLane,
                mutateIntent ? Ref("altered-branch") : request.BranchRef,
                request.RealizationRef,
                request.ExpectedSnapshotId,
                request.ExpectedRevision,
                request.PrincipalRef,
                request.SessionRef,
                request.PermissionSnapshotRef,
                request.PermissionProvenanceRefs,
                request.QualificationRefs,
                request.InputRefs,
                request.Parameters,
                request.ParametersSha256,
                "2000-01-01T00:00:00Z",
                "2000-01-01T00:05:00Z",
                "00000000-0000-4000-8000-000000000003",
                request.DryRun,
                request.DryRun ? null : request.ConfirmedWritePlanHash,
                request.DryRun ? null : "content-bound-single-use-confirmation",
                "00000000-0000-4000-8000-000000000004",
                new SignatureEnvelope("SYNTHETIC_TEST_PROFILE", "test-key", "test-principal", "test-signature", "2000-01-01T00:00:00Z", Provenance));
            return Task.FromResult(new PreparedCommand(envelope, "BROKER_PROSE_NOT_AUTHORITY", "BROKER_PROSE_NOT_TARGET", "BROKER_PROSE_NOT_ROLLBACK_TRUTH"));
        }

        public Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken)
        {
            Submitted.Add(envelope);
            bool hasPlan = envelope.CommandType != "world_execution.preflight";
            JsonElement? plan = hasPlan ? Plan.Clone() : null;
            string? planHash = hasPlan ? PlanHash : null;
            TypedRef? receipt = hasPlan ? ValidationReceipt : Ref("validation");
            if (envelope.DryRun && fault == FaultMode.DryRunPlanHashMismatch) planHash = CanonicalJson.Sha256(ChangedPlan);
            if (envelope.DryRun && fault == FaultMode.DryRunReceiptOmitted) receipt = null;
            if (!envelope.DryRun && fault == FaultMode.CommitReceiptSwapped) receipt = Receipt('c');
            if (!envelope.DryRun && fault == FaultMode.CommitPlanChanged)
            {
                plan = ChangedPlan.Clone();
                planHash = CanonicalJson.Sha256(ChangedPlan);
            }
            if (!envelope.DryRun && fault == FaultMode.SignedEnvelopeMutated && envelope.InputRefs is TypedRef[] mutable)
                mutable[0] = Ref("mutated-input");
            return Task.FromResult(new CommandResultProjection(
                $"command-{Submitted.Count}", "correlation", "COMPLETED", envelope.DryRun ? "NO_OP" : "COMMITTED", null,
                receipt, Ref("authorization"), null, [], Ref("audit"), envelope.DryRun ? [] : ["SUCCESSOR_EXECUTION_STORE"],
                plan, planHash));
        }

        public ValueTask DisposeAsync() => ValueTask.CompletedTask;

        private static TypedRef Ref(string id) => TypedRef.Object($"urn:elba:test:{id}", "1", new string(id[0] is >= 'a' and <= 'f' ? id[0] : 'a', 64));
        private static TypedRef Receipt(char value)
        {
            string digest = new(value, 64);
            return TypedRef.Object($"urn:elba:audit-receipt:{digest}", "17", digest);
        }
    }
}
