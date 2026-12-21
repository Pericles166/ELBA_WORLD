using ElbaWorld.ControlCenter.Services.Contracts;
namespace ElbaWorld.ControlCenter.Services.Navigation;
public sealed record DeepLink(string Route,string ObjectId,string? Revision,IReadOnlyDictionary<string,string> Query,bool RequiresRevisionSelection);
public sealed class NavigationService : INavigationService
{
    private static readonly HashSet<string> Schemes = ["elba"];
    private static readonly HashSet<string> Routes =
    [
        "overview", "operations", "world", "entities", "entity", "events", "event", "branches", "branch", "proposal",
        "observations", "source", "access-event", "observation", "questions", "question", "activity-plan", "agent-run",
        "evidence-item", "citation", "claim", "claim-evidence-link", "explanation", "comparison", "submissions", "submission",
        "independence", "synthesis", "revision", "product", "governance", "qualification", "provenance", "artifact", "diagnostics",
    ];
    private static readonly HashSet<string> RevisionedObjectRoutes =
    [
        "world", "entity", "event", "branch", "proposal", "source", "access-event", "observation", "question", "activity-plan", "agent-run",
        "evidence-item", "citation", "claim", "claim-evidence-link", "explanation", "comparison", "submission", "independence",
        "synthesis", "revision", "product", "qualification", "artifact",
    ];
    public DeepLink Resolve(string deepLink)
    {
        if (!Uri.TryCreate(deepLink,UriKind.Absolute,out Uri? uri)
            || !Schemes.Contains(uri.Scheme)
            || !Routes.Contains(uri.Host)
            || !string.IsNullOrEmpty(uri.UserInfo)
            || !uri.IsDefaultPort
            || !string.IsNullOrEmpty(uri.Fragment)) throw new ArgumentException("Unsupported deep link.",nameof(deepLink));
        string[] parts=uri.AbsolutePath.Trim('/').Split('/',StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length > 1) throw new ArgumentException("Deep link contains an unsupported path shape.", nameof(deepLink));
        string id=parts.Length == 1 ? Uri.UnescapeDataString(parts[0]) : uri.Host;
        var query=uri.Query.TrimStart('?').Split('&',StringSplitOptions.RemoveEmptyEntries).Select(item=>item.Split('=',2)).ToDictionary(item=>Uri.UnescapeDataString(item[0]),item=>item.Length>1?Uri.UnescapeDataString(item[1]):"");
        string? revision = query.GetValueOrDefault("revision");
        string? sha256 = query.GetValueOrDefault("sha256");
        if (sha256 is not null && (sha256.Length != 64 || sha256.Any(character => !Uri.IsHexDigit(character))))
            throw new ArgumentException("Immutable hash is invalid.", nameof(deepLink));
        return new DeepLink(uri.Host,id,revision,query,parts.Length == 1 && RevisionedObjectRoutes.Contains(uri.Host) && string.IsNullOrWhiteSpace(revision));
    }
}
