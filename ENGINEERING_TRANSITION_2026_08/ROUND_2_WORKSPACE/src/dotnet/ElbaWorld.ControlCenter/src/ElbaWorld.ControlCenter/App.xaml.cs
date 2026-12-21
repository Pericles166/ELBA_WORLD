using System.Windows;
using System.Windows.Markup;
using ElbaWorld.ControlCenter.Localization;
using ElbaWorld.ControlCenter.Services;
using ElbaWorld.ControlCenter.Services.Diagnostics;
using ElbaWorld.ControlCenter.Shell;

namespace ElbaWorld.ControlCenter;

public partial class App : Application
{
    protected override void OnStartup(StartupEventArgs e)
    {
        if (e.Args.Length > 0 && string.Equals(e.Args[0], "--package-smoke", StringComparison.Ordinal))
        {
            base.OnStartup(e);
            int exitCode = PackageSmokeVerifier.Run(
                e.Args.Length == 2 ? e.Args[1] : string.Empty,
                Resources,
                Console.Out);
            Environment.ExitCode = exitCode;
            Shutdown(exitCode);
            return;
        }
        if (e.Args.Length > 0 && string.Equals(e.Args[0], "--capture-principal-views", StringComparison.Ordinal))
        {
            base.OnStartup(e);
            ShutdownMode = ShutdownMode.OnExplicitShutdown;
            int exitCode = PrincipalViewCaptureRunner.Run(
                e.Args.Length == 2 ? e.Args[1] : string.Empty,
                Resources,
                Console.Out);
            Environment.ExitCode = exitCode;
            Shutdown(exitCode);
            return;
        }
        var culture = LocalizationCatalog.ConfigureFromEnvironment();
        FrameworkElement.LanguageProperty.OverrideMetadata(
            typeof(FrameworkElement),
            new FrameworkPropertyMetadata(XmlLanguage.GetLanguage(culture.IetfLanguageTag)));
        base.OnStartup(e);
        IControlPlaneFacade facade = ControlPlaneBootstrap.CreateFromEnvironment();
        var window = new ShellWindow { DataContext = new ShellViewModel(facade) };
        MainWindow = window;
        window.Show();
    }
}
