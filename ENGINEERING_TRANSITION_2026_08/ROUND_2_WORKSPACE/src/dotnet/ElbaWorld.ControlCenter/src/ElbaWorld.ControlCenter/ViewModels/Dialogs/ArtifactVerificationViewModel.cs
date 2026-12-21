namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class ArtifactVerificationViewModel() : DialogViewModelBase("Artifact and dependency verification") { public string ExpectedHash { get; set; } = ""; public string ActualHash { get; set; } = ""; public bool Matches => ExpectedHash == ActualHash && ExpectedHash.Length == 64; }
