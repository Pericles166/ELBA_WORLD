using System.Windows;

namespace ElbaWorld.ControlCenter.Services.Navigation;

public sealed class InAppNavigationSession
{
    private readonly NavigationService _resolver = new();
    public static InAppNavigationSession Shared { get; } = new();

    public event Action<DeepLink>? NavigationRequested;
    public DeepLink? Current { get; private set; }
    public string? LastCopiedDeepLink { get; private set; }

    public async Task<string> CopyAsync(string deepLink, CancellationToken cancellationToken)
    {
        _ = _resolver.Resolve(deepLink);
        LastCopiedDeepLink = deepLink;
        cancellationToken.ThrowIfCancellationRequested();
        try
        {
            if (Application.Current?.Dispatcher is { } dispatcher)
            {
                await dispatcher.InvokeAsync(() => Clipboard.SetText(deepLink));
                return "COPIED_TO_CLIPBOARD";
            }
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The immutable deep link remains available in this session even
            // when clipboard policy or a headless test host denies clipboard.
        }
        return "COPIED_TO_IN_APP_SESSION";
    }

    public DeepLink Navigate(string deepLink)
    {
        Current = _resolver.Resolve(deepLink);
        NavigationRequested?.Invoke(Current);
        return Current;
    }
}
