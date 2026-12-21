using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.IO;
using System.Windows;
using System.Windows.Markup;
using ElbaWorld.ControlCenter.Localization;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.Shell;

namespace ElbaWorld.ControlCenter.Services;

/// <summary>
/// Query-independent package identity check.  It never constructs a facade,
/// starts the Python control host, loads principal identity, or opens a window.
/// </summary>
public static class PackageSmokeVerifier
{
    public const string SchemaVersion = "elba.control-center.package-smoke.v1";

#if ELBA_PACKAGED_CANDIDATE
    private static readonly bool IsPackagedCandidateBuild = true;
#else
    private static readonly bool IsPackagedCandidateBuild = false;
#endif

    public static int Run(string expectedBindingPath, ResourceDictionary resources, TextWriter output)
    {
        var failures = new List<string>();
        string applicationHash = "UNAVAILABLE";
        string applicationVersion = "UNAVAILABLE";
        string runtimeRelative = "OUTSIDE_PACKAGE";
        bool processInsidePackage = false;
        string expectedSchemaHash = "UNAVAILABLE";
        string actualSchemaHash = "UNAVAILABLE";
        string expectedRouteHash = "UNAVAILABLE";
        string actualRouteHash = "UNAVAILABLE";
        string bindingId = "UNAVAILABLE";
        int viewRegistryCount = NavigationRegistry.PrincipalRoutes.Count;
        int principalViewCount = CountDataTemplates(resources);
        int uiResourceCount = CountResources(resources, typeof(App).Assembly);
        string[] cultures = [];

        try
        {
            string bindingPath = Path.GetFullPath(expectedBindingPath);
            if (!File.Exists(bindingPath)) throw new InvalidOperationException("EXPECTED_BINDING_MISSING");
            string controlRoot = Path.GetDirectoryName(bindingPath) ?? throw new InvalidOperationException("EXPECTED_BINDING_PARENT_MISSING");
            if (!string.Equals(Path.GetFileName(controlRoot), "control", StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("EXPECTED_BINDING_NOT_IN_CONTROL_ROOT");
            string packageRoot = Directory.GetParent(controlRoot)?.FullName
                ?? throw new InvalidOperationException("PACKAGE_ROOT_MISSING");
            PackagedPathBoundaryValidator.EnsureNoReparseComponents(
                packageRoot, bindingPath, "EXPECTED_BINDING_REPARSE_POINT");

            using JsonDocument document = JsonDocument.Parse(File.ReadAllBytes(bindingPath));
            JsonElement binding = document.RootElement;
            PackagedControlBindingValidation validated = PackagedControlBindingValidator.Validate(binding);
            bindingId = validated.BindingId;
            string componentVersion = validated.ComponentVersion;
            expectedSchemaHash = validated.SchemaCatalogSha256;
            expectedRouteHash = validated.RouteCatalogSha256;
            string schemaPath = ResolveInside(controlRoot, validated.SchemaCatalog);
            string routePath = ResolveInside(controlRoot, validated.RouteCatalog);
            actualSchemaHash = Sha256File(schemaPath);
            actualRouteHash = Sha256File(routePath);
            if (!string.Equals(expectedSchemaHash, actualSchemaHash, StringComparison.Ordinal)) failures.Add("SCHEMA_MANIFEST_HASH_MISMATCH");
            if (!string.Equals(expectedRouteHash, actualRouteHash, StringComparison.Ordinal)) failures.Add("ROUTE_CATALOG_HASH_MISMATCH");
            ClientRouteCatalog routeCatalog = ClientRouteCatalog.Load(routePath);
            if (!string.Equals(routeCatalog.Sha256, expectedRouteHash, StringComparison.Ordinal)) failures.Add("ROUTE_CATALOG_PARSE_BINDING_MISMATCH");

            Assembly application = typeof(App).Assembly;
            string assemblyPath = application.Location;
            applicationHash = Sha256File(assemblyPath);
            applicationVersion = application.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion
                ?? application.GetName().Version?.ToString(3)
                ?? "UNAVAILABLE";
            if (!applicationVersion.StartsWith(componentVersion, StringComparison.Ordinal)) failures.Add("APPLICATION_VERSION_BINDING_MISMATCH");
            if (!TryRelativeInside(packageRoot, assemblyPath, out _)) failures.Add("APPLICATION_ASSEMBLY_OUTSIDE_PACKAGE");
            else PackagedPathBoundaryValidator.EnsureNoReparseComponents(
                packageRoot, assemblyPath, "APPLICATION_ASSEMBLY_REPARSE_POINT");

            string? processPath = Environment.ProcessPath;
            processInsidePackage = processPath is not null && TryRelativeInside(packageRoot, processPath, out _);
            if (!processInsidePackage) failures.Add("PROCESS_PATH_OUTSIDE_PACKAGE");
            else PackagedPathBoundaryValidator.EnsureNoReparseComponents(
                packageRoot, processPath!, "PROCESS_PATH_REPARSE_POINT");
            string runtimeDirectory = RuntimeEnvironment.GetRuntimeDirectory();
            if (TryRelativeInside(packageRoot, runtimeDirectory, out string relativeRuntime))
            {
                PackagedPathBoundaryValidator.EnsureNoReparseComponents(
                    packageRoot, runtimeDirectory, "RUNTIME_DIRECTORY_REPARSE_POINT");
                runtimeRelative = NormalizeRelative(relativeRuntime);
            }
            else failures.Add("RUNTIME_DIRECTORY_OUTSIDE_PACKAGE");

            cultures = LocalizationCatalog.SupportedCultures
                .Where(culture => Directory.Exists(Path.Combine(packageRoot, culture))
                    && Directory.EnumerateFiles(Path.Combine(packageRoot, culture), "*.resources.dll", SearchOption.TopDirectoryOnly).Any())
                .OrderBy(culture => culture, StringComparer.Ordinal)
                .ToArray();
            if (!cultures.SequenceEqual(LocalizationCatalog.SupportedCultures.OrderBy(value => value, StringComparer.Ordinal)))
                failures.Add("LOCALIZATION_RESOURCES_INCOMPLETE");
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or JsonException or InvalidOperationException or ArgumentException or ProtocolException)
        {
            failures.Add(exception.Message);
        }

        if (viewRegistryCount != 12) failures.Add("VIEW_REGISTRY_COUNT_INVALID");
        if (principalViewCount != 12) failures.Add("PRINCIPAL_VIEW_COUNT_INVALID");
        if (uiResourceCount < 12) failures.Add("UI_RESOURCE_COUNT_INVALID");
        if (!IsPackagedCandidateBuild) failures.Add("PACKAGED_CANDIDATE_COMPILE_IDENTITY_MISSING");

        var result = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["actual_route_catalog_sha256"] = actualRouteHash,
            ["actual_schema_manifest_sha256"] = actualSchemaHash,
            ["application_assembly_sha256"] = applicationHash,
            ["application_version"] = applicationVersion,
            ["bootstrap_mode"] = "HEADLESS_NO_WINDOW",
            ["control_binding_id"] = bindingId,
            ["control_host_started"] = false,
            ["expected_route_catalog_sha256"] = expectedRouteHash,
            ["expected_schema_manifest_sha256"] = expectedSchemaHash,
            ["failures"] = failures.Distinct(StringComparer.Ordinal).OrderBy(value => value, StringComparer.Ordinal).ToArray(),
            ["localization_cultures"] = cultures,
            ["packaged_candidate_build"] = IsPackagedCandidateBuild,
            ["principal_view_count"] = principalViewCount,
            ["process_path_inside_package"] = processInsidePackage,
            ["runtime_directory_relative"] = runtimeRelative,
            ["schema_version"] = SchemaVersion,
            ["status"] = failures.Count == 0 ? "PASS" : "FAIL",
            ["ui_resource_count"] = uiResourceCount,
            ["view_registry_count"] = viewRegistryCount,
        };
        JsonElement serialized = JsonSerializer.SerializeToElement(result, ProtocolJson.Options);
        output.WriteLine(Encoding.UTF8.GetString(CanonicalJson.Serialize(serialized)));
        output.Flush();
        return failures.Count == 0 ? 0 : 1;
    }

    private static int CountDataTemplates(ResourceDictionary dictionary) =>
        dictionary.Values.OfType<DataTemplate>().Count()
        + dictionary.MergedDictionaries.Sum(CountDataTemplates);

    private static int CountResources(ResourceDictionary dictionary, Assembly assembly) =>
        dictionary.Count
        + dictionary.MergedDictionaries.Sum(item => CountResources(item, assembly))
        + assembly.GetManifestResourceNames().Length;

    private static string ResolveInside(string root, string relative)
    {
        return PackagedPathBoundaryValidator.ResolveExistingInside(
            root,
            relative.Replace('/', Path.DirectorySeparatorChar),
            "EXPECTED_BINDING_PATH_INVALID_OR_REPARSE_POINT");
    }

    private static bool TryRelativeInside(string root, string path, out string relative)
    {
        string fullRoot = Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string fullPath = Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        relative = Path.GetRelativePath(fullRoot, fullPath);
        return !Path.IsPathFullyQualified(relative)
            && relative != ".."
            && !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal)
            && !relative.StartsWith(".." + Path.AltDirectorySeparatorChar, StringComparison.Ordinal);
    }

    private static string NormalizeRelative(string value) => value.Replace(Path.DirectorySeparatorChar, '/').TrimEnd('/') + "/";
    private static string Sha256File(string path) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
}
