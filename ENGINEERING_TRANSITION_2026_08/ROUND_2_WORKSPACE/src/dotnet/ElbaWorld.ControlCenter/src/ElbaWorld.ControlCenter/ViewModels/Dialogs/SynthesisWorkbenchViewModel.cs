namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public sealed class SynthesisWorkbenchViewModel() : DialogViewModelBase("Synthesis workbench") { public string EvidenceCutoffRef { get; set; } = ""; public int ContestedClaimCount { get; set; } public string RevisionHash { get; set; } = ""; }
