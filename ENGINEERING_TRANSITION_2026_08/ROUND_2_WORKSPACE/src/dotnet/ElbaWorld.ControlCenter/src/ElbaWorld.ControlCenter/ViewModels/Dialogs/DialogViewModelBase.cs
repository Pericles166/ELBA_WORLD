using System.Collections.ObjectModel;
using ElbaWorld.ControlCenter.Models.Presentation;
using ElbaWorld.ControlCenter.Services.Navigation;
namespace ElbaWorld.ControlCenter.ViewModels.Dialogs;
public abstract class DialogViewModelBase(string title) : ViewModelBase
{
    private string _state = "NOT_LOADED";
    private string _boundIdentity = "NOT_BOUND";
    private string _boundRevision = "UNRESOLVED";
    private string _boundHash = "UNBOUND";
    private string _boundService = "NOT_BOUND";
    private string _boundOperation = "NOT_BOUND";
    public string Title { get; } = title;
    public string State { get => _state; protected set => Set(ref _state, value); }
    public string BoundIdentity { get => _boundIdentity; private set => Set(ref _boundIdentity, value); }
    public string BoundRevision { get => _boundRevision; private set => Set(ref _boundRevision, value); }
    public string BoundHash { get => _boundHash; private set => Set(ref _boundHash, value); }
    public string BoundService { get => _boundService; private set => Set(ref _boundService, value); }
    public string BoundOperation { get => _boundOperation; private set => Set(ref _boundOperation, value); }
    public string BindingSummary => $"{Title}; {State}; {BoundIdentity}@{BoundRevision}#{BoundHash}; {BoundService}/{BoundOperation}";
    public ObservableCollection<PresentationField> Fields { get; } = [];
    public ObservableCollection<string> EvidenceRefs { get; } = [];
    public ObservableCollection<string> ValidationFindings { get; } = [];
    public bool HasBlockingFinding => ValidationFindings.Count > 0;

    public void Bind(StructuredItemProjection item, QuerySectionProjection section)
    {
        BoundIdentity = item.Identity;
        BoundRevision = item.RevisionId ?? "UNRESOLVED";
        BoundHash = item.Sha256 ?? "UNBOUND";
        BoundService = item.ServiceId;
        BoundOperation = item.OperationId;
        State = section.LoadState;
        Replace(Fields, item.Fields);
        Replace(EvidenceRefs, item.SourceRefs.Select(reference =>
            $"{reference.ObjectId ?? reference.ArtifactPathHint}@{reference.RevisionId}#{reference.Sha256}"));
        Replace(ValidationFindings, section.Issues
            .Where(issue => issue.Severity is "ERROR" or "BLOCKING")
            .Select(issue => $"{issue.Code}:{issue.ReasonKey}:{issue.Summary}"));
        Raise(nameof(BindingSummary));
        Raise(nameof(HasBlockingFinding));
    }

    public void RequireRevision(DeepLink link)
    {
        BoundIdentity = link.ObjectId;
        BoundRevision = "CHOOSER_REQUIRED";
        BoundHash = link.Query.GetValueOrDefault("sha256") ?? "UNBOUND";
        BoundService = "DEEP_LINK";
        BoundOperation = link.Route;
        State = "REVISION_CHOOSER_REQUIRED";
        Fields.Clear();
        ValidationFindings.Clear();
        EvidenceRefs.Clear();
        Raise(nameof(BindingSummary));
        Raise(nameof(HasBlockingFinding));
    }

    private static void Replace<T>(ObservableCollection<T> target, IEnumerable<T> values)
    {
        target.Clear();
        foreach (T value in values) target.Add(value);
    }
}
