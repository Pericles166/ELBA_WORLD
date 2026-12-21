using System.Windows;
namespace ElbaWorld.ControlCenter.Shell;
public partial class ShellWindow : Window
{
    public ShellWindow()
    {
        InitializeComponent();
    }
    protected override async void OnClosed(EventArgs e)
    {
        try
        {
            if (DataContext is IAsyncDisposable disposable) await disposable.DisposeAsync();
        }
        finally { base.OnClosed(e); }
    }
    private void SkipToContent(object sender, RoutedEventArgs e) => MainContent.Focus();
}
