using ElbaWorld.ControlCenter.Services.Transport;
using System.IO;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services;

public sealed record PackagedCommandBrokerBinding(
    string Status,
    string? Protocol,
    string? Executable,
    string? ExecutableSha256,
    bool IsProvisioned);

public sealed record PackagedControlBindingValidation(
    string BindingId,
    string ComponentVersion,
    string SchemaCatalog,
    string SchemaCatalogSha256,
    string RouteCatalog,
    string RouteCatalogSha256,
    PackagedCommandBrokerBinding CommandBroker);

/// <summary>
/// Pure, closed-schema validator shared by normal packaged bootstrap and the
/// headless package-smoke entry point. Digest text is deliberately canonical:
/// a semantically equivalent upper-case SHA-256 value is not the same binding.
/// </summary>
public static class PackagedControlBindingValidator
{
    private static readonly string[] RequiredFields =
    [
        "authority_effect", "binding_id", "command_broker", "component_version", "contract_version",
        "control_module_origin_sha256", "dotnet_runtime_identity_sha256", "ehs_module_origin_sha256",
        "implementation_source_commit", "implementation_source_tree",
        "predecessor_commit", "predecessor_tag", "profile", "python_executable", "python_runtime_identity_sha256",
        "python_sha256", "python_source_root", "required_capabilities", "route_catalog", "route_catalog_sha256",
        "schema_catalog", "schema_catalog_sha256", "schema_version", "world_runtime_module_origin_sha256",
        "wp15_origin_commit", "wp15_origin_tag"
    ];

    private static readonly string[] RequiredBrokerFields =
    [
        "authority_requirement", "credentials_embedded", "executable", "executable_sha256", "protocol", "status"
    ];

    public static PackagedControlBindingValidation Validate(JsonElement root)
    {
        if (root.ValueKind != JsonValueKind.Object || !HasExactFields(root, RequiredFields)
            || RequiredString(root, "schema_version") != "1.3.0"
            || RequiredString(root, "component_version") != "3.0.0"
            || RequiredString(root, "predecessor_commit") != "acbc07e266adbb62281e6748fe21aa84b0451c0c"
            || RequiredString(root, "predecessor_tag") != "round2/wp15-control-plane-integration-hardened"
            || RequiredString(root, "wp15_origin_commit") != "0e76b39ad6f93a1f51bd203f3d79816c02898247"
            || RequiredString(root, "wp15_origin_tag") != "round2/wp15-control-plane-complete"
            || !IsGitObjectId(RequiredString(root, "implementation_source_commit"))
            || !IsGitObjectId(RequiredString(root, "implementation_source_tree"))
            || RequiredString(root, "authority_effect") != "NONE"
            || RequiredString(root, "profile") != "NONOFFICIAL_DEVELOPMENT")
            throw InvalidBinding();

        string pythonExecutable = RequireRelativePath(root, "python_executable");
        string pythonSourceRoot = RequireRelativePath(root, "python_source_root");
        string schemaCatalog = RequireRelativePath(root, "schema_catalog");
        string routeCatalog = RequireRelativePath(root, "route_catalog");
        string contractVersion = RequiredString(root, "contract_version");
        if (pythonExecutable != "runtime/python/python.exe"
            || pythonSourceRoot != "python"
            || schemaCatalog != "contracts/v3/schema_catalog.json"
            || routeCatalog != "contracts/v3/protocol/route-catalog.json"
            || contractVersion != "3.0.0")
            throw InvalidBinding();
        JsonElement capabilities = root.GetProperty("required_capabilities");
        if (capabilities.ValueKind != JsonValueKind.Array
            || capabilities.GetArrayLength() != 0)
            throw InvalidBinding();

        string[] hashes =
        [
            "python_sha256", "python_runtime_identity_sha256", "dotnet_runtime_identity_sha256",
            "control_module_origin_sha256", "ehs_module_origin_sha256", "world_runtime_module_origin_sha256",
            "schema_catalog_sha256", "route_catalog_sha256", "binding_id"
        ];
        if (hashes.Any(name => !IsLowercaseSha256(RequiredString(root, name)))) throw InvalidBinding();

        JsonElement broker = root.GetProperty("command_broker");
        if (broker.ValueKind != JsonValueKind.Object || !HasExactFields(broker, RequiredBrokerFields)
            || RequiredBoolean(broker, "credentials_embedded")
            || RequiredString(broker, "authority_requirement") != "SIGNED_PACKAGE_ACTIVE_RELEASE_TRUST_POLICY")
            throw new ProtocolException("PACKAGED_COMMAND_BROKER_BINDING_INVALID");

        string brokerStatus = RequiredString(broker, "status");
        string? brokerProtocol = OptionalString(broker, "protocol");
        string? brokerExecutable = OptionalString(broker, "executable");
        string? brokerSha256 = OptionalString(broker, "executable_sha256");
        bool brokerProvisioned = brokerStatus == "PROVISIONED_PACKAGE_BOUND_EXTERNAL_CREDENTIALS";
        if (brokerProvisioned)
        {
            if (brokerProtocol != ExternalCommandDraftProvider.Protocol
                || !IsSafeRelativePath(brokerExecutable)
                || !IsLowercaseSha256(brokerSha256))
                throw new ProtocolException("PACKAGED_COMMAND_BROKER_BINDING_INVALID");
        }
        else if (brokerStatus != "UNPROVISIONED_EXTERNAL_AUTHENTICATION_BINDING_REQUIRED"
            || brokerProtocol is not null || brokerExecutable is not null || brokerSha256 is not null)
        {
            throw new ProtocolException("PACKAGED_COMMAND_BROKER_BINDING_INVALID");
        }

        string recomputed = ComputeBindingId(root);
        string bindingId = RequiredString(root, "binding_id");
        if (!string.Equals(recomputed, bindingId, StringComparison.Ordinal)) throw InvalidBinding();

        return new PackagedControlBindingValidation(
            bindingId,
            RequiredString(root, "component_version"),
            schemaCatalog,
            RequiredString(root, "schema_catalog_sha256"),
            routeCatalog,
            RequiredString(root, "route_catalog_sha256"),
            new PackagedCommandBrokerBinding(brokerStatus, brokerProtocol, brokerExecutable, brokerSha256, brokerProvisioned));
    }

    private static bool HasExactFields(JsonElement value, IEnumerable<string> required) =>
        value.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal)
            .SequenceEqual(required.Order(StringComparer.Ordinal), StringComparer.Ordinal);

    private static string RequiredString(JsonElement root, string property)
    {
        if (!root.TryGetProperty(property, out JsonElement value)
            || value.ValueKind != JsonValueKind.String
            || string.IsNullOrWhiteSpace(value.GetString())) throw InvalidBinding();
        return value.GetString()!;
    }

    private static bool RequiredBoolean(JsonElement root, string property)
    {
        if (!root.TryGetProperty(property, out JsonElement value)
            || value.ValueKind is not (JsonValueKind.True or JsonValueKind.False)) throw InvalidBinding();
        return value.GetBoolean();
    }

    private static string? OptionalString(JsonElement root, string property)
    {
        JsonElement value = root.GetProperty(property);
        if (value.ValueKind == JsonValueKind.Null) return null;
        if (value.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(value.GetString()))
            throw new ProtocolException("PACKAGED_COMMAND_BROKER_BINDING_INVALID");
        return value.GetString();
    }

    private static string RequireRelativePath(JsonElement root, string property)
    {
        string value = RequiredString(root, property);
        if (!IsSafeRelativePath(value)) throw InvalidBinding();
        return value;
    }

    private static bool IsSafeRelativePath(string? value)
    {
        if (string.IsNullOrWhiteSpace(value) || Path.IsPathFullyQualified(value)
            || value.IndexOfAny([':', '|', '*', '?', '"', '<', '>', '\0']) >= 0) return false;
        string[] segments = value.Replace('\\', '/').Split('/');
        return segments.All(segment => segment.Length > 0 && segment is not "." and not "..");
    }

    public static bool IsLowercaseSha256(string? value) => value is { Length: 64 }
        && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static bool IsGitObjectId(string? value) => value is { Length: 40 }
        && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static ProtocolException InvalidBinding() => new("PACKAGED_CONTROL_BINDING_INVALID");

    public static string ComputeBindingId(JsonElement root)
    {
        JsonElement broker = root.GetProperty("command_broker");
        JsonElement capabilities = root.GetProperty("required_capabilities");
        string brokerMaterial = string.Join("|",
            RequiredString(broker, "status"),
            OptionalString(broker, "protocol"),
            OptionalString(broker, "executable"),
            OptionalString(broker, "executable_sha256"),
            RequiredBoolean(broker, "credentials_embedded"),
            RequiredString(broker, "authority_requirement"));
        string material = string.Join("|",
            RequiredString(root, "schema_version"),
            RequiredString(root, "component_version"),
            RequiredString(root, "contract_version"),
            RequiredString(root, "predecessor_commit"),
            RequiredString(root, "predecessor_tag"),
            RequiredString(root, "wp15_origin_commit"),
            RequiredString(root, "wp15_origin_tag"),
            RequiredString(root, "implementation_source_commit"),
            RequiredString(root, "implementation_source_tree"),
            RequiredString(root, "python_executable"),
            RequiredString(root, "python_sha256"),
            RequiredString(root, "python_runtime_identity_sha256"),
            RequiredString(root, "dotnet_runtime_identity_sha256"),
            RequiredString(root, "python_source_root"),
            RequiredString(root, "control_module_origin_sha256"),
            RequiredString(root, "ehs_module_origin_sha256"),
            RequiredString(root, "world_runtime_module_origin_sha256"),
            RequiredString(root, "schema_catalog"),
            RequiredString(root, "schema_catalog_sha256"),
            RequiredString(root, "route_catalog"),
            RequiredString(root, "route_catalog_sha256"),
            capabilities.GetArrayLength().ToString(CultureInfo.InvariantCulture),
            brokerMaterial,
            RequiredString(root, "authority_effect"),
            RequiredString(root, "profile"));
        return Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(material)));
    }
}

public static class PackagedPathBoundaryValidator
{
    public static string ResolveExistingInside(string root, string relative, string reason)
    {
        if (string.IsNullOrWhiteSpace(relative) || Path.IsPathFullyQualified(relative)
            || relative.IndexOfAny([':', '|', '*', '?', '"', '<', '>', '\0']) >= 0)
            throw new ProtocolException(reason);
        string fullRoot = Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string resolved = Path.GetFullPath(Path.Combine(fullRoot, relative));
        string boundary = fullRoot + Path.DirectorySeparatorChar;
        if (!resolved.StartsWith(boundary, StringComparison.OrdinalIgnoreCase)
            || (!File.Exists(resolved) && !Directory.Exists(resolved)))
            throw new ProtocolException(reason);
        EnsureNoReparseComponents(fullRoot, resolved, reason);
        return resolved;
    }

    public static void EnsureNoReparseComponents(string root, string path, string reason)
    {
        string fullRoot = Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string fullPath = Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string boundary = fullRoot + Path.DirectorySeparatorChar;
        if (!fullPath.Equals(fullRoot, StringComparison.OrdinalIgnoreCase)
            && !fullPath.StartsWith(boundary, StringComparison.OrdinalIgnoreCase))
            throw new ProtocolException(reason);
        string? cursor = fullPath;
        while (cursor is not null)
        {
            if ((File.GetAttributes(cursor) & FileAttributes.ReparsePoint) != 0)
                throw new ProtocolException(reason);
            if (cursor.Equals(fullRoot, StringComparison.OrdinalIgnoreCase)) return;
            cursor = Path.GetDirectoryName(cursor);
        }
        throw new ProtocolException(reason);
    }
}

/// <summary>
/// Validates the machine-provisioned trust root required by a signed package.
/// The anchor must be outside the package tree, so package content can never
/// declare its own signer or release authority.
/// </summary>
public static class BootstrapReleaseTrustAnchorValidator
{
    public const string AnchorSchemaVersion = "elba.control-center.bootstrap-release-trust-anchor.v1";

    public static string DefaultAnchorPath => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),
        "ELBA WORLD", "ControlCenterV3", "trust", "release-bootstrap-trust-anchor.json");

    public static void Validate(
        string packageRoot,
        string anchorPath,
        string packagedTrustPolicySha256,
        string releaseSignerThumbprint,
        string authoritySignerThumbprint,
        string authorityArtifactSha256)
    {
        string package = Path.GetFullPath(packageRoot);
        string anchor = Path.GetFullPath(anchorPath);
        if (IsInside(package, anchor) || !File.Exists(anchor)
            || HasReparsePointInExistingPath(anchor))
            throw new ProtocolException("EXTERNAL_RELEASE_TRUST_ANCHOR_REQUIRED");

        using JsonDocument document = JsonDocument.Parse(File.ReadAllBytes(anchor));
        JsonElement root = document.RootElement;
        string[] fields =
        [
            "authority_artifact_sha256", "authority_signer_thumbprint", "packaged_trust_policy_sha256",
            "product", "release_signer_thumbprint", "schema_version", "status"
        ];
        if (root.ValueKind != JsonValueKind.Object
            || !root.EnumerateObject().Select(item => item.Name).Order(StringComparer.Ordinal)
                .SequenceEqual(fields.Order(StringComparer.Ordinal), StringComparer.Ordinal)
            || root.GetProperty("schema_version").GetString() != AnchorSchemaVersion
            || root.GetProperty("status").GetString() != "ACTIVE"
            || root.GetProperty("product").GetString() != "ELBA WORLD V3 Control Center"
            || !PackagedControlBindingValidator.IsLowercaseSha256(packagedTrustPolicySha256)
            || !PackagedControlBindingValidator.IsLowercaseSha256(authorityArtifactSha256)
            || !IsThumbprint(releaseSignerThumbprint)
            || !IsThumbprint(authoritySignerThumbprint)
            || root.GetProperty("packaged_trust_policy_sha256").GetString() != packagedTrustPolicySha256
            || root.GetProperty("release_signer_thumbprint").GetString() != releaseSignerThumbprint
            || root.GetProperty("authority_signer_thumbprint").GetString() != authoritySignerThumbprint
            || root.GetProperty("authority_artifact_sha256").GetString() != authorityArtifactSha256)
            throw new ProtocolException("EXTERNAL_RELEASE_TRUST_ANCHOR_INVALID");
    }

    private static bool IsThumbprint(string? value) => value is { Length: 40 }
        && value.All(character => character is >= '0' and <= '9' or >= 'A' and <= 'F');

    private static bool HasReparsePointInExistingPath(string path)
    {
        string? cursor = path;
        while (!string.IsNullOrEmpty(cursor))
        {
            if ((File.GetAttributes(cursor) & FileAttributes.ReparsePoint) != 0) return true;
            string? parent = Path.GetDirectoryName(cursor);
            if (string.Equals(parent, cursor, StringComparison.OrdinalIgnoreCase)) break;
            cursor = parent;
        }
        return false;
    }

    private static bool IsInside(string root, string path)
    {
        string relative = Path.GetRelativePath(root, path);
        return relative == "." || (!Path.IsPathFullyQualified(relative)
            && relative != ".."
            && !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal)
            && !relative.StartsWith(".." + Path.AltDirectorySeparatorChar, StringComparison.Ordinal));
    }
}
