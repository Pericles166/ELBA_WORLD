using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Presentation;
public static class ArtifactNavigationService
{
    public static string ImmutableDeepLink(TypedRef reference)
    {
        if (string.IsNullOrWhiteSpace(reference.ObjectId) || string.IsNullOrWhiteSpace(reference.RevisionId))
            throw new ArgumentException("An immutable object link requires object and revision identities.", nameof(reference));
        return $"elba://artifact/{Uri.EscapeDataString(reference.ObjectId)}?revision={Uri.EscapeDataString(reference.RevisionId)}&sha256={reference.Sha256}";
    }
}
