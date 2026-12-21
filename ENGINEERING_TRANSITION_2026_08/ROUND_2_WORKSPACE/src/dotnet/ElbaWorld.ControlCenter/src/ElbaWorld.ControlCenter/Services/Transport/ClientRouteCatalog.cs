using System.Security.Cryptography;
using System.IO;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services.Transport;

public sealed class ClientRouteCatalog
{
    private readonly Dictionary<(string Service, string Operation), (string Method, string Path)> _queries = new();
    private readonly Dictionary<string, (string Method, string Path)> _commands = new(StringComparer.Ordinal);
    private readonly HashSet<string> _capabilities = new(StringComparer.Ordinal);
    public string Sha256 { get; }
    public string ContractVersion { get; private set; } = string.Empty;
    public IReadOnlyCollection<string> Capabilities => _capabilities.Order(StringComparer.Ordinal).ToArray();

    private ClientRouteCatalog(string sha256) => Sha256 = sha256;

    public static ClientRouteCatalog Load(string path)
    {
        byte[] raw = File.ReadAllBytes(path);
        var catalog = new ClientRouteCatalog(Convert.ToHexStringLower(SHA256.HashData(raw)));
        using JsonDocument document = JsonDocument.Parse(raw);
        catalog.ContractVersion = document.RootElement.GetProperty("contract_version").GetString()
            ?? throw new ProtocolException("ROUTE_CONTRACT_VERSION_MISSING");
        JsonElement routes = document.RootElement.TryGetProperty("entries", out JsonElement entries) ? entries : document.RootElement.GetProperty("routes");
        foreach (JsonElement route in routes.EnumerateArray())
        {
            string kind = route.GetProperty("kind").GetString()?.ToUpperInvariant() ?? "";
            string method = route.GetProperty("method").GetString()?.ToUpperInvariant() ?? "";
            string routePath = route.GetProperty("path").GetString() ?? "";
            if (kind == "QUERY")
            {
                string[] segments = routePath.Split('/', StringSplitOptions.RemoveEmptyEntries);
                if (segments.Length != 5 || segments[0] != "api" || segments[1] != "v3" || segments[2] != "query" || method != "GET") throw new ProtocolException("ROUTE_CATALOG_INVALID");
                string operation = route.TryGetProperty("operation", out JsonElement operationElement) ? operationElement.GetString() ?? segments[4] : segments[4];
                if (string.IsNullOrWhiteSpace(operation) || !catalog._queries.TryAdd((segments[3], operation), (method, routePath)))
                    throw new ProtocolException("ROUTE_CATALOG_DUPLICATE_QUERY");
                if (!catalog._capabilities.Add($"query:{segments[3]}:{segments[4]}"))
                    throw new ProtocolException("ROUTE_CATALOG_DUPLICATE_QUERY_CAPABILITY");
                if (!string.Equals(operation, segments[4], StringComparison.Ordinal)
                    && !catalog._queries.TryAdd((segments[3], segments[4]), (method, routePath)))
                    throw new ProtocolException("ROUTE_CATALOG_DUPLICATE_QUERY_PATH_ID");
            }
            else if (kind == "COMMAND")
            {
                string command = route.GetProperty("command_type").GetString() ?? "";
                if (string.IsNullOrWhiteSpace(command) || method != "POST" || routePath != $"/api/v3/commands/{command}" || !catalog._commands.TryAdd(command, (method, routePath))) throw new ProtocolException("ROUTE_CATALOG_INVALID");
                if (!catalog._capabilities.Add($"command:{command}")) throw new ProtocolException("ROUTE_CATALOG_DUPLICATE_COMMAND_CAPABILITY");
            }
            else throw new ProtocolException("ROUTE_CATALOG_INVALID");
        }
        int queryCount = routes.EnumerateArray().Count(item => item.GetProperty("kind").GetString()?.Equals("QUERY", StringComparison.OrdinalIgnoreCase) == true);
        if (queryCount != 81 || catalog._commands.Count != 69) throw new ProtocolException("ROUTE_COUNT_MISMATCH");
        return catalog;
    }

    public (string Method, string Path) Query(string service, string operation) =>
        _queries.TryGetValue((service, operation), out var route) ? route : throw new ProtocolException("ROUTE_NOT_FOUND");
    public (string Method, string Path) Command(string commandType) =>
        _commands.TryGetValue(commandType, out var route) ? route : throw new ProtocolException("ROUTE_NOT_FOUND");
}
