using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.IO;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using ElbaWorld.ControlCenter.Models.Generated;
using ElbaWorld.ControlCenter.Services.Contracts;
using ElbaWorld.ControlCenter.Services.Transport;
using ElbaWorld.ControlCenter.Shell;

namespace ElbaWorld.ControlCenter.Services.Diagnostics;

/// <summary>
/// Renders the twelve production principal DataTemplates on an STA thread with
/// deterministic, typed read projections. It never starts the control host,
/// loads signing material, submits a command, or writes outside the explicit
/// caller-supplied capture directory.
/// </summary>
public static class PrincipalViewCaptureRunner
{
    public const string SchemaVersion = "elba.control-center.principal-view-capture.v1";
    public const int PixelWidth = 1600;
    public const int PixelHeight = 1000;
    private static readonly string[] PlaceholderMarkers =
    [
        "TODO", "PLACEHOLDER", "NOT IMPLEMENTED", "COMING SOON", "LOREM IPSUM",
    ];

    public static int Run(string outputDirectory, ResourceDictionary resources, TextWriter output)
    {
        var captures = new List<SortedDictionary<string, object?>>(12);
        var failures = new List<string>();
        try
        {
            if (Thread.CurrentThread.GetApartmentState() != ApartmentState.STA)
                throw new InvalidOperationException("CAPTURE_REQUIRES_STA");
            string destination = PrepareDestination(outputDirectory);
            using var facade = new SynchronousFacadeScope(new DeterministicCaptureFacade());
            IReadOnlyList<NavigationItem> navigation = NavigationRegistry.Create(facade.Value);
            if (navigation.Count != 12) throw new InvalidOperationException("PRINCIPAL_VIEW_REGISTRY_NOT_TWELVE");

            var imageHashes = new HashSet<string>(StringComparer.Ordinal);
            for (int index = 0; index < navigation.Count; index++)
            {
                NavigationItem item = navigation[index];
                item.Page.RefreshPageAsync(CancellationToken.None).GetAwaiter().GetResult();
                item.Page.LoadRequiredWorkflowsAsync(CancellationToken.None).GetAwaiter().GetResult();
                CaptureProjection capture = Capture(item, resources, destination, index + 1);
                if (!imageHashes.Add(capture.Sha256))
                    throw new InvalidOperationException($"IDENTICAL_PRINCIPAL_VIEW_CAPTURE:{item.Route}");
                captures.Add(new SortedDictionary<string, object?>(StringComparer.Ordinal)
                {
                    ["distinct_sample_colors"] = capture.DistinctSampleColors,
                    ["file"] = capture.File,
                    ["nonblank"] = true,
                    ["nonidentical"] = true,
                    ["non_background_pixels"] = capture.NonBackgroundPixels,
                    ["pixel_height"] = PixelHeight,
                    ["pixel_width"] = PixelWidth,
                    ["route"] = item.Route,
                    ["sha256"] = capture.Sha256,
                    ["placeholder_free"] = true,
                    ["text_element_count"] = capture.TextElementCount,
                    ["title"] = item.Page.Title,
                });
            }
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or InvalidOperationException or ArgumentException)
        {
            failures.Add(exception.Message);
        }

        var result = new SortedDictionary<string, object?>(StringComparer.Ordinal)
        {
            ["bootstrap_mode"] = "STA_DETERMINISTIC_TYPED_CAPTURE",
            ["capture_count"] = captures.Count,
            ["captures"] = captures,
            ["control_host_started"] = false,
            ["failures"] = failures,
            ["pixel_height"] = PixelHeight,
            ["pixel_width"] = PixelWidth,
            ["schema_version"] = SchemaVersion,
            ["status"] = failures.Count == 0 && captures.Count == 12 ? "PASS" : "FAIL",
        };
        JsonElement serialized = JsonSerializer.SerializeToElement(result, ProtocolJson.Options);
        output.WriteLine(Encoding.UTF8.GetString(CanonicalJson.Serialize(serialized)));
        output.Flush();
        return failures.Count == 0 && captures.Count == 12 ? 0 : 1;
    }

    private static CaptureProjection Capture(
        NavigationItem item,
        ResourceDictionary resources,
        string destination,
        int ordinal)
    {
        DataTemplate template = ResolvePrincipalTemplate(resources, item.Page.GetType());
        if (template.LoadContent() is not FrameworkElement principalView)
            throw new InvalidOperationException($"PRINCIPAL_DATA_TEMPLATE_CONTENT_INVALID:{item.Route}");
        principalView.DataContext = item.Page;
        principalView.HorizontalAlignment = HorizontalAlignment.Stretch;
        principalView.VerticalAlignment = VerticalAlignment.Stretch;
        var surface = new Border
        {
            Width = PixelWidth,
            Height = PixelHeight,
            Background = resources["ShellBackground"] as Brush ?? Brushes.White,
            Child = principalView,
            SnapsToDevicePixels = true,
            UseLayoutRounding = true,
        };
        var host = new Window
        {
            Title = $"ELBA WORLD capture {item.Page.Title}",
            Content = surface,
            Width = PixelWidth,
            Height = PixelHeight,
            Left = -32000,
            Top = -32000,
            WindowStartupLocation = WindowStartupLocation.Manual,
            WindowStyle = WindowStyle.None,
            ResizeMode = ResizeMode.NoResize,
            ShowActivated = false,
            ShowInTaskbar = false,
            Background = surface.Background,
        };
        try
        {
            host.Show();
            PumpDispatcher();
            principalView.ApplyTemplate();
            surface.Measure(new Size(PixelWidth, PixelHeight));
            surface.Arrange(new Rect(0, 0, PixelWidth, PixelHeight));
            surface.UpdateLayout();
            PumpDispatcher();
            if (VisualTreeHelper.GetChildrenCount(principalView) == 0)
                throw new InvalidOperationException($"PRINCIPAL_DATA_TEMPLATE_NOT_RENDERED:{item.Route}");

            IReadOnlyList<string> visibleText = CollectVisibleText(surface);
            if (visibleText.Count < 8 || !visibleText.Any(value => value.Contains(item.Page.Title, StringComparison.Ordinal)))
                throw new InvalidOperationException($"PRINCIPAL_VIEW_TEXT_INCOMPLETE:{item.Route}:{visibleText.Count}:{string.Join('|', visibleText.Take(8))}");
            string? marker = PlaceholderMarkers.FirstOrDefault(candidate =>
                visibleText.Any(value => value.Contains(candidate, StringComparison.OrdinalIgnoreCase)));
            if (marker is not null)
                throw new InvalidOperationException($"PLACEHOLDER_TEXT_RENDERED:{item.Route}:{marker}");

            var bitmap = new RenderTargetBitmap(PixelWidth, PixelHeight, 96, 96, PixelFormats.Pbgra32);
            bitmap.Render(surface);
            PixelAnalysis analysis = Analyze(bitmap);
            if (analysis.NonBackgroundPixels < 20_000 || analysis.DistinctSampleColors < 24)
                throw new InvalidOperationException($"BLANK_OR_UNRENDERED_CAPTURE:{item.Route}");

            string route = new Uri(item.Route).Host;
            string fileName = $"{ordinal:00}-{route}.png";
            string path = Path.Combine(destination, fileName);
            var encoder = new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(bitmap));
            using (var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                encoder.Save(stream);
            string hash = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
            return new(fileName, hash, analysis.NonBackgroundPixels, analysis.DistinctSampleColors, visibleText.Count);
        }
        finally
        {
            host.Close();
            PumpDispatcher();
        }
    }

    private static void PumpDispatcher()
    {
        var frame = new DispatcherFrame();
        Dispatcher.CurrentDispatcher.BeginInvoke(
            DispatcherPriority.ContextIdle,
            new Action(() => frame.Continue = false));
        Dispatcher.PushFrame(frame);
    }

    private static DataTemplate ResolvePrincipalTemplate(ResourceDictionary dictionary, Type viewModelType)
    {
        DataTemplate? template = dictionary.Values.OfType<DataTemplate>()
            .FirstOrDefault(candidate => Equals(candidate.DataType, viewModelType));
        if (template is not null) return template;
        foreach (ResourceDictionary merged in dictionary.MergedDictionaries)
        {
            template = ResolvePrincipalTemplateOrNull(merged, viewModelType);
            if (template is not null) return template;
        }
        throw new InvalidOperationException($"PRINCIPAL_DATA_TEMPLATE_MISSING:{viewModelType.Name}");
    }

    private static DataTemplate? ResolvePrincipalTemplateOrNull(ResourceDictionary dictionary, Type viewModelType)
    {
        DataTemplate? template = dictionary.Values.OfType<DataTemplate>()
            .FirstOrDefault(candidate => Equals(candidate.DataType, viewModelType));
        if (template is not null) return template;
        foreach (ResourceDictionary merged in dictionary.MergedDictionaries)
        {
            template = ResolvePrincipalTemplateOrNull(merged, viewModelType);
            if (template is not null) return template;
        }
        return null;
    }

    private static PixelAnalysis Analyze(BitmapSource bitmap)
    {
        int stride = bitmap.PixelWidth * 4;
        byte[] pixels = new byte[stride * bitmap.PixelHeight];
        bitmap.CopyPixels(pixels, stride, 0);
        uint background = Pixel(pixels, 0);
        int nonBackground = 0;
        var colors = new HashSet<uint>();
        for (int pixel = 0; pixel < bitmap.PixelWidth * bitmap.PixelHeight; pixel++)
        {
            int offset = pixel * 4;
            uint color = Pixel(pixels, offset);
            if (ColorDistance(color, background) > 18) nonBackground++;
            if (pixel % 17 == 0) colors.Add(color);
        }
        return new(nonBackground, colors.Count);
    }

    private static uint Pixel(byte[] pixels, int offset) =>
        (uint)(pixels[offset] | pixels[offset + 1] << 8 | pixels[offset + 2] << 16 | pixels[offset + 3] << 24);

    private static int ColorDistance(uint left, uint right) =>
        Math.Abs((int)(left & 0xff) - (int)(right & 0xff))
        + Math.Abs((int)(left >> 8 & 0xff) - (int)(right >> 8 & 0xff))
        + Math.Abs((int)(left >> 16 & 0xff) - (int)(right >> 16 & 0xff))
        + Math.Abs((int)(left >> 24 & 0xff) - (int)(right >> 24 & 0xff));

    private static IReadOnlyList<string> CollectVisibleText(DependencyObject root)
    {
        var values = new List<string>();
        Walk(root, values);
        return values;
    }

    private static void Walk(DependencyObject value, ICollection<string> output)
    {
        if (value is TextBlock text && !string.IsNullOrWhiteSpace(text.Text)) output.Add(text.Text.Trim());
        if (value is ContentControl content && content.Content is string contentText && !string.IsNullOrWhiteSpace(contentText))
            output.Add(contentText.Trim());
        if (value is HeaderedContentControl header && header.Header is string headerText && !string.IsNullOrWhiteSpace(headerText))
            output.Add(headerText.Trim());
        for (int index = 0; index < VisualTreeHelper.GetChildrenCount(value); index++)
            Walk(VisualTreeHelper.GetChild(value, index), output);
    }

    private static string PrepareDestination(string outputDirectory)
    {
        if (string.IsNullOrWhiteSpace(outputDirectory) || !Path.IsPathFullyQualified(outputDirectory))
            throw new ArgumentException("CAPTURE_OUTPUT_ABSOLUTE_PATH_REQUIRED");
        string destination = Path.GetFullPath(outputDirectory);
        string? root = Path.GetPathRoot(destination);
        if (string.Equals(destination.TrimEnd(Path.DirectorySeparatorChar), root?.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("CAPTURE_OUTPUT_ROOT_FORBIDDEN");
        Directory.CreateDirectory(destination);
        if (Directory.EnumerateFileSystemEntries(destination).Any())
            throw new InvalidOperationException("CAPTURE_OUTPUT_NOT_EMPTY");
        return destination;
    }

    private sealed class DeterministicCaptureFacade : IControlPlaneFacade
    {
        private static readonly string[] LaneKinds =
        [
            "FOUNDATIONAL_CANON", "EXECUTION_ACTUAL", "CANON", "EHS_RESEARCH", "TRANCHE_REVIEW",
            "ENSEMBLE", "COUNTERFACTUAL", "BENCHMARK", "DIAGNOSTIC", "INTERVENTION_PROPOSAL",
        ];
        private static readonly string[] ClockKinds =
        [
            "OCCURRENCE_WORLD_VALID", "ACTOR_KNOWLEDGE", "RECORD_CREATION_REVISION", "ARCHIVE_ACCESS",
            "EHS_ACQUISITION", "INTERPRETATION_REVIEW", "PUBLICATION", "SYSTEM_TRANSACTION_SUPERSESSION",
        ];
        public string ConnectionState => "CAPTURE_READ_ONLY";
        public bool HasCommandSigningContext => false;
        public TypedRef? SessionRef => null;
        public event EventHandler? ConnectionStateChanged { add { } remove { } }

        public Task<PageProjection> QueryPageAsync(
            string serviceId,
            string operationId,
            string snapshotToken,
            CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            TypedRef source = Ref($"{serviceId}:{operationId}");
            string digest = Digest($"projection:{serviceId}:{operationId}");
            string item = Encoding.UTF8.GetString(CanonicalJson.Serialize(JsonSerializer.SerializeToElement(new
            {
                object_id = $"urn:elba:capture:{serviceId}:{operationId}",
                revision_id = "capture-r1",
                sha256 = digest,
                object_kind = operationId,
                status = "READ_ONLY_CAPTURE",
                summary = $"Deterministic typed projection for {operationId}",
                valid_time = "1891-01-01",
                coverage = serviceId,
                source_ref = source,
            }, ProtocolJson.Options)));
            return Task.FromResult(new PageProjection(
                "snapshot-capture-r1",
                DateTimeOffset.Parse("1891-01-01T00:00:00Z"),
                "READY",
                false,
                [],
                LaneKinds.Select(kind => new LaneProjection(kind, $"{kind}:CAPTURE", "CURRENT", "EXACT", source, source, null, "1891-01-01T00:00:00Z")).ToArray(),
                ClockKinds.Select(kind => new HistoricalClockProjection(kind, "1891-01-01", "DAY", "CURRENT", source, source, null)).ToArray(),
                LaneKinds.Select(kind => new StatusFrontierProjection(kind, $"{kind}:CAPTURE", "CURRENT", source, [source], "1891-01-01T00:00:00Z", null)).ToArray(),
                [], [], [item], [source], [], [], "VERIFIED", "READY"));
        }

        public Task<PreparedCommand> PrepareCommandAsync(CommandPreparationRequest request, CancellationToken cancellationToken) =>
            Task.FromException<PreparedCommand>(new ProtocolException("CAPTURE_MODE_COMMANDS_DISABLED"));
        public Task<CommandResultProjection> SubmitAsync(CommandEnvelope envelope, CancellationToken cancellationToken) =>
            Task.FromException<CommandResultProjection>(new ProtocolException("CAPTURE_MODE_COMMANDS_DISABLED"));
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;

        private static TypedRef Ref(string value)
        {
            string digest = Digest(value);
            return TypedRef.Object($"urn:elba:capture-ref:{digest}", "capture-r1", digest);
        }
        private static string Digest(string value) =>
            Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
    }

    private sealed class SynchronousFacadeScope(IControlPlaneFacade value) : IDisposable
    {
        public IControlPlaneFacade Value { get; } = value;
        public void Dispose() => Value.DisposeAsync().AsTask().GetAwaiter().GetResult();
    }

    private sealed record CaptureProjection(
        string File,
        string Sha256,
        int NonBackgroundPixels,
        int DistinctSampleColors,
        int TextElementCount);
    private sealed record PixelAnalysis(int NonBackgroundPixels, int DistinctSampleColors);
}
