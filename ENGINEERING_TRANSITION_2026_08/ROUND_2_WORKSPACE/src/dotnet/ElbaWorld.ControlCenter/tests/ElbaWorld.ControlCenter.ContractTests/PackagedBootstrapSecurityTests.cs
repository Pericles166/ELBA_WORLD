using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Transport;

namespace ElbaWorld.ControlCenter.ContractTests;

public static class PackagedBootstrapSecurityTests
{
    public static async Task Run(Action<bool, string> assert)
    {
        JsonObject valid = CreateValidBinding();
        using (JsonDocument document = JsonDocument.Parse(valid.ToJsonString()))
        {
            PackagedControlBindingValidation result = PackagedControlBindingValidator.Validate(document.RootElement);
            assert(result.BindingId == valid["binding_id"]!.GetValue<string>(), "shared-packaged-binding-validator-accepts-canonical-binding");
        }

        JsonObject extraField = (JsonObject)valid.DeepClone();
        extraField["undeclared_extension"] = true;
        assert(RejectsBinding(extraField), "package-smoke-and-startup-reject-extra-binding-field");

        JsonObject uppercaseHash = (JsonObject)valid.DeepClone();
        uppercaseHash["python_sha256"] = uppercaseHash["python_sha256"]!.GetValue<string>().ToUpperInvariant();
        assert(RejectsBinding(uppercaseHash), "package-smoke-and-startup-reject-uppercase-sha256");

        JsonObject wrongProfile = (JsonObject)valid.DeepClone();
        wrongProfile["profile"] = "OFFICIAL";
        assert(RejectsBinding(wrongProfile), "package-smoke-and-startup-reject-profile-drift");

        JsonObject contractDrift = (JsonObject)valid.DeepClone();
        contractDrift["contract_version"] = "3.0.1";
        assert(RejectsBinding(contractDrift), "binding-id-covers-contract-version-drift");

        JsonObject alternateSafePath = (JsonObject)valid.DeepClone();
        alternateSafePath["schema_catalog"] = "contracts/v3/alternate.json";
        Rebind(alternateSafePath);
        assert(RejectsBinding(alternateSafePath), "packaged-binding-rejects-noncanonical-safe-path");

        JsonObject explicitCapability = (JsonObject)valid.DeepClone();
        explicitCapability["required_capabilities"] = new JsonArray("query:forged:capability");
        Rebind(explicitCapability);
        assert(RejectsBinding(explicitCapability), "packaged-binding-rejects-capability-closure-drift");

        JsonObject traversalPath = (JsonObject)valid.DeepClone();
        traversalPath["python_source_root"] = "../python";
        assert(RejectsBinding(traversalPath), "package-smoke-and-startup-reject-relative-path-traversal");

        await AssertMissingBindingMarkersFailClosed(assert);
        AssertExternalTrustAnchor(assert);
    }

    private static bool RejectsBinding(JsonObject value)
    {
        try
        {
            using JsonDocument document = JsonDocument.Parse(value.ToJsonString());
            _ = PackagedControlBindingValidator.Validate(document.RootElement);
            return false;
        }
        catch (ProtocolException exception)
        {
            return exception.ReasonKey == "PACKAGED_CONTROL_BINDING_INVALID";
        }
    }

    private static void Rebind(JsonObject value)
    {
        using JsonDocument document = JsonDocument.Parse(value.ToJsonString());
        value["binding_id"] = PackagedControlBindingValidator.ComputeBindingId(document.RootElement);
    }

    private static async Task AssertMissingBindingMarkersFailClosed(Action<bool, string> assert)
    {
        MethodInfo creator = typeof(ControlPlaneBootstrap).GetMethod("Create", BindingFlags.NonPublic | BindingFlags.Static)
            ?? throw new InvalidOperationException("CONTROL_PLANE_BOOTSTRAP_FACTORY_MISSING");
        string? prior = Environment.GetEnvironmentVariable("ELBA_CONTROL_PYTHON");
        try
        {
            foreach (string marker in new[] { "manifest", "release-metadata" })
            {
                string packageRoot = Path.Combine(Path.GetTempPath(), $"elba-wp16-binding-marker-{Guid.NewGuid():N}");
                try
                {
                    Directory.CreateDirectory(packageRoot);
                    if (marker == "manifest")
                        await File.WriteAllTextAsync(Path.Combine(packageRoot, "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json"), "{}");
                    else
                        Directory.CreateDirectory(Path.Combine(packageRoot, "release-metadata"));
                    Environment.SetEnvironmentVariable("ELBA_CONTROL_PYTHON", "C:\\forged\\python.exe");
                    var unavailable = (IControlPlaneFacade?)creator.Invoke(null, [packageRoot, true])
                        ?? throw new InvalidOperationException("CONTROL_PLANE_BOOTSTRAP_RESULT_MISSING");
                    PageProjection projection = await unavailable.QueryPageAsync("project-status-service", "query-status", "test", CancellationToken.None);
                    assert(projection.Issues.Single().DiagnosticReason == "PACKAGED_CONTROL_BINDING_MISSING",
                        $"{marker}-cannot-downgrade-to-ambient-development-binding");
                    await unavailable.DisposeAsync();
                }
                finally
                {
                    if (Directory.Exists(packageRoot)) Directory.Delete(packageRoot, recursive: true);
                }
            }
        }
        finally
        {
            Environment.SetEnvironmentVariable("ELBA_CONTROL_PYTHON", prior);
        }
    }

    private static void AssertExternalTrustAnchor(Action<bool, string> assert)
    {
        string scratch = Path.Combine(Path.GetTempPath(), $"elba-wp16-trust-anchor-{Guid.NewGuid():N}");
        string packageRoot = Path.Combine(scratch, "package");
        string externalRoot = Path.Combine(scratch, "machine-trust");
        string anchorPath = Path.Combine(externalRoot, "release-bootstrap-trust-anchor.json");
        const string policyHash = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        const string authorityHash = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
        const string releaseSigner = "1111111111111111111111111111111111111111";
        const string authoritySigner = "2222222222222222222222222222222222222222";
        try
        {
            Directory.CreateDirectory(packageRoot);
            Directory.CreateDirectory(externalRoot);
            var anchor = new JsonObject
            {
                ["schema_version"] = BootstrapReleaseTrustAnchorValidator.AnchorSchemaVersion,
                ["status"] = "ACTIVE",
                ["product"] = "ELBA WORLD V3 Control Center",
                ["packaged_trust_policy_sha256"] = policyHash,
                ["release_signer_thumbprint"] = releaseSigner,
                ["authority_signer_thumbprint"] = authoritySigner,
                ["authority_artifact_sha256"] = authorityHash,
            };
            File.WriteAllText(anchorPath, anchor.ToJsonString());
            BootstrapReleaseTrustAnchorValidator.Validate(
                packageRoot, anchorPath, policyHash, releaseSigner, authoritySigner, authorityHash);
            assert(true, "signed-package-trust-requires-matching-external-anchor");

            string packageAnchor = Path.Combine(packageRoot, "self-declared-anchor.json");
            File.Copy(anchorPath, packageAnchor);
            bool selfDeclaredRejected = false;
            try
            {
                BootstrapReleaseTrustAnchorValidator.Validate(
                    packageRoot, packageAnchor, policyHash, releaseSigner, authoritySigner, authorityHash);
            }
            catch (ProtocolException exception)
            {
                selfDeclaredRejected = exception.ReasonKey == "EXTERNAL_RELEASE_TRUST_ANCHOR_REQUIRED";
            }
            assert(selfDeclaredRejected, "package-contained-policy-cannot-self-declare-release-trust");

            bool authorityMismatchRejected = false;
            try
            {
                BootstrapReleaseTrustAnchorValidator.Validate(
                    packageRoot, anchorPath, policyHash, releaseSigner, authoritySigner, new string('c', 64));
            }
            catch (ProtocolException exception)
            {
                authorityMismatchRejected = exception.ReasonKey == "EXTERNAL_RELEASE_TRUST_ANCHOR_INVALID";
            }
            assert(authorityMismatchRejected, "external-anchor-binds-authority-artifact-exactly");
        }
        finally
        {
            if (Directory.Exists(scratch)) Directory.Delete(scratch, recursive: true);
        }
    }

    private static JsonObject CreateValidBinding()
    {
        string pythonHash = new('a', 64);
        string pythonRuntimeHash = new('b', 64);
        string dotnetRuntimeHash = new('c', 64);
        string controlHash = new('d', 64);
        string ehsHash = new('e', 64);
        string worldHash = new('f', 64);
        string schemaHash = new('1', 64);
        string routeHash = new('2', 64);
        string implementationCommit = new('3', 40);
        string implementationTree = new('4', 40);
        const string brokerStatus = "UNPROVISIONED_EXTERNAL_AUTHENTICATION_BINDING_REQUIRED";
        const string authorityRequirement = "SIGNED_PACKAGE_ACTIVE_RELEASE_TRUST_POLICY";
        string material = string.Join("|",
            "1.3.0", "3.0.0", "3.0.0",
            "acbc07e266adbb62281e6748fe21aa84b0451c0c", "round2/wp15-control-plane-integration-hardened",
            "0e76b39ad6f93a1f51bd203f3d79816c02898247", "round2/wp15-control-plane-complete",
            implementationCommit, implementationTree,
            "runtime/python/python.exe", pythonHash, pythonRuntimeHash, dotnetRuntimeHash, "python",
            controlHash, ehsHash, worldHash,
            "contracts/v3/schema_catalog.json", schemaHash,
            "contracts/v3/protocol/route-catalog.json", routeHash,
            "0", string.Join("|", brokerStatus, null, null, null, false, authorityRequirement),
            "NONE", "NONOFFICIAL_DEVELOPMENT");
        string bindingId = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(material)));
        return new JsonObject
        {
            ["schema_version"] = "1.3.0",
            ["binding_id"] = bindingId,
            ["component_version"] = "3.0.0",
            ["predecessor_commit"] = "acbc07e266adbb62281e6748fe21aa84b0451c0c",
            ["predecessor_tag"] = "round2/wp15-control-plane-integration-hardened",
            ["wp15_origin_commit"] = "0e76b39ad6f93a1f51bd203f3d79816c02898247",
            ["wp15_origin_tag"] = "round2/wp15-control-plane-complete",
            ["implementation_source_commit"] = implementationCommit,
            ["implementation_source_tree"] = implementationTree,
            ["python_executable"] = "runtime/python/python.exe",
            ["python_sha256"] = pythonHash,
            ["python_runtime_identity_sha256"] = pythonRuntimeHash,
            ["dotnet_runtime_identity_sha256"] = dotnetRuntimeHash,
            ["python_source_root"] = "python",
            ["control_module_origin_sha256"] = controlHash,
            ["ehs_module_origin_sha256"] = ehsHash,
            ["world_runtime_module_origin_sha256"] = worldHash,
            ["schema_catalog"] = "contracts/v3/schema_catalog.json",
            ["schema_catalog_sha256"] = schemaHash,
            ["route_catalog"] = "contracts/v3/protocol/route-catalog.json",
            ["route_catalog_sha256"] = routeHash,
            ["contract_version"] = "3.0.0",
            ["required_capabilities"] = new JsonArray(),
            ["command_broker"] = new JsonObject
            {
                ["status"] = brokerStatus,
                ["protocol"] = null,
                ["executable"] = null,
                ["executable_sha256"] = null,
                ["credentials_embedded"] = false,
                ["authority_requirement"] = authorityRequirement,
            },
            ["authority_effect"] = "NONE",
            ["profile"] = "NONOFFICIAL_DEVELOPMENT",
        };
    }
}
